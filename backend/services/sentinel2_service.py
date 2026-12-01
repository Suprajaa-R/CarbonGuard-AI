"""Real Sentinel-2 L2A NDVI summaries from Copernicus Data Space.

This service authenticates server-side with OAuth client credentials and queries the
Statistical API. It never generates simulated observations. Results cover a
coordinate-centered context window, not a validated project boundary.
"""

from __future__ import annotations

import json
import math
import os
import time
from datetime import date, timedelta
from typing import Dict, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SENTINEL_HUB_STATS_URL = "https://sh.dataspace.copernicus.eu/statistics/v1"
CDSE_TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"


class Sentinel2Fetcher:
    """
    Queries real Sentinel-2 L2A summaries for two project-date windows.
    OAuth credentials are required; missing credentials or observations are
    returned as unavailable by the agent and are never replaced with simulation.
    """

    _token_cache: Dict[str, Tuple[str, float]] = {}

    def __init__(self, client_id: Optional[str] = None, client_secret: Optional[str] = None):
        self.client_id = client_id or os.getenv("SENTINEL_HUB_CLIENT_ID", "")
        self.client_secret = client_secret or os.getenv("SENTINEL_HUB_CLIENT_SECRET", "")

    def get_bbox(self, lat: float, lon: float, buffer_m: int = 500) -> Tuple:
        """Convert lat/lon + buffer to bounding box (min_lon, min_lat, max_lon, max_lat)."""
        # 1 degree ≈ 111km; buffer in degrees
        buf_deg_lat = buffer_m / 111_000
        buf_deg_lon = buffer_m / (111_000 * math.cos(math.radians(lat)))
        return (
            lon - buf_deg_lon,
            lat - buf_deg_lat,
            lon + buf_deg_lon,
            lat + buf_deg_lat,
        )

    def _access_token(self) -> str:
        """Get/cache a server-side OAuth token using the official CDSE client flow."""
        if not self.client_id or not self.client_secret:
            raise RuntimeError("Sentinel Hub credentials are not configured")
        cached = self._token_cache.get(self.client_id)
        if cached and cached[1] > time.monotonic() + 30:
            return cached[0]
        body = urlencode({
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }).encode("utf-8")
        request = Request(
            CDSE_TOKEN_URL,
            data=body,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=20) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise RuntimeError(f"Copernicus OAuth returned HTTP {exc.code}") from None
        except (URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"Could not reach Copernicus OAuth: {exc}") from None
        token = payload.get("access_token")
        if not token:
            raise RuntimeError("Copernicus OAuth response did not contain an access token")
        expires_in = max(60, int(payload.get("expires_in", 300)))
        self._token_cache[self.client_id] = (token, time.monotonic() + expires_in)
        return token

    @staticmethod
    def _post_json(url: str, payload: Dict, token: str) -> Dict:
        request = Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=90) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            # Keep credentials and response headers out of returned error text.
            raise RuntimeError(f"Copernicus Statistics API returned HTTP {exc.code}") from None
        except (URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"Could not reach Copernicus Statistics API: {exc}") from None

    @staticmethod
    def _date_window(anchor: date, today: date, radius_days: int = 30) -> Tuple[date, date]:
        start = max(anchor - timedelta(days=radius_days), date(2015, 6, 23))
        end = min(anchor + timedelta(days=radius_days), today)
        if start > end:
            raise RuntimeError("Requested Sentinel-2 observation period is in the future")
        return start, end

    def _mean_ndvi_for_window(
        self, token: str, bbox: Tuple[float, float, float, float],
        start: date, end: date, lat: float,
    ) -> Tuple[float, int]:
        evalscript = """
//VERSION=3
function setup() {
  return {
    input: [{bands: ["B04", "B08", "SCL", "dataMask"], units: "REFLECTANCE"}],
    output: [
      {id: "ndvi", bands: 1, sampleType: "FLOAT32"},
      {id: "dataMask", bands: 1}
    ]
  };
}
function evaluatePixel(sample) {
  const invalidScl = [0, 1, 3, 8, 9, 10, 11].includes(sample.SCL);
  const valid = sample.dataMask > 0 && !invalidScl;
  const denom = sample.B08 + sample.B04;
  const ndvi = denom > 0 ? (sample.B08 - sample.B04) / denom : 0;
  return {ndvi: [ndvi], dataMask: [valid ? 1 : 0]};
}
"""
        # CRS84 bounds use degrees. Use approximately 10 m cells at the AOI latitude.
        resy = 10.0 / 110574.0
        resx = 10.0 / (111320.0 * max(abs(math.cos(math.radians(lat))), 0.01))
        time_from = f"{start.isoformat()}T00:00:00Z"
        time_to = f"{end.isoformat()}T23:59:59Z"
        payload = {
            "input": {
                "bounds": {
                    "bbox": list(bbox),
                    "properties": {"crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"},
                },
                "data": [{
                    "type": "sentinel-2-l2a",
                    "dataFilter": {"timeRange": {"from": time_from, "to": time_to},
                                   "maxCloudCoverage": 30},
                    "processing": {"harmonizeValues": "true"},
                }],
            },
            "aggregation": {
                "timeRange": {"from": time_from, "to": time_to},
                "aggregationInterval": {"of": "P10D"},
                "lastIntervalBehavior": "SHORTEN",
                "evalscript": evalscript,
                "resx": resx,
                "resy": resy,
            },
        }
        result = self._post_json(SENTINEL_HUB_STATS_URL, payload, token)
        weighted_total = 0.0
        total_pixels = 0
        for item in result.get("data", []):
            band = item.get("outputs", {}).get("ndvi", {}).get("bands", {}).get("B0", {})
            stats = band.get("stats", {})
            mean = stats.get("mean")
            count = max(
                0,
                int(stats.get("sampleCount") or 0) - int(stats.get("noDataCount") or 0),
            )
            if mean is not None and count > 0 and math.isfinite(float(mean)):
                weighted_total += float(mean) * count
                total_pixels += count
        if total_pixels == 0:
            raise RuntimeError(f"No valid, cloud-filtered Sentinel-2 observations for {start} to {end}")
        return weighted_total / total_pixels, total_pixels

    def get_ndvi_statistics(
        self, lat: float, lon: float, baseline_date: str, monitoring_date: str,
        buffer_m: int = 500,
    ) -> Dict:
        """Get real, cloud-filtered Sentinel-2 L2A mean NDVI for two date windows."""
        token = self._access_token()
        today = date.today()
        baseline_anchor = date.fromisoformat(baseline_date[:10])
        monitoring_end = date.fromisoformat(monitoring_date[:10])
        # Compare the baseline season against the latest available matching
        # season, rather than comparing different months and calling it change.
        year = min(monitoring_end.year, today.year)
        try:
            monitoring_anchor = date(year, baseline_anchor.month, baseline_anchor.day)
        except ValueError:  # e.g. Feb 29 in a non-leap year
            monitoring_anchor = date(year, baseline_anchor.month, 28)
        if monitoring_anchor > min(monitoring_end, today):
            year -= 1
            try:
                monitoring_anchor = date(year, baseline_anchor.month, baseline_anchor.day)
            except ValueError:
                monitoring_anchor = date(year, baseline_anchor.month, 28)
        if monitoring_anchor < baseline_anchor:
            raise RuntimeError("No later same-season observation period is available yet")
        base_start, base_end = self._date_window(baseline_anchor, today)
        monitor_start, monitor_end = self._date_window(monitoring_anchor, today)
        bbox = self.get_bbox(lat, lon, buffer_m)
        baseline_mean, baseline_count = self._mean_ndvi_for_window(
            token, bbox, base_start, base_end, lat
        )
        monitoring_mean, monitoring_count = self._mean_ndvi_for_window(
            token, bbox, monitor_start, monitor_end, lat
        )
        return {
            "baseline_ndvi_mean": baseline_mean,
            "monitoring_ndvi_mean": monitoring_mean,
            "baseline_valid_samples": baseline_count,
            "monitoring_valid_samples": monitoring_count,
            "baseline_window": f"{base_start.isoformat()}..{base_end.isoformat()}",
            "monitoring_window": f"{monitor_start.isoformat()}..{monitor_end.isoformat()}",
            "monitoring_anchor_date": monitoring_anchor.isoformat(),
            "bbox": bbox,
            "analysis_backend": "copernicus_statistics_api",
        }

