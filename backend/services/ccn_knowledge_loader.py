"""
CCN Knowledge Base Loader
Loads Smithsonian Coastal Carbon Network (CCN) scientific data into ChromaDB.
Provides agents with real-world baseline carbon stock data for validation.

Data source: CCN Data Library v1.7.0
https://doi.org/10.25573/serc.21565671
"""

import csv
import math
import os
from typing import Dict, List, Optional
from backend.services.document_processor import DocumentProcessor


CCN_DATA_DIR = os.path.join(
    os.path.dirname(__file__),
    "..", "..",
    "CCN-Data-Library-main", "data", "CCN_synthesis"
)

CCN_COLLECTION = "ccn_knowledge"


class CCNKnowledgeLoader:
    """
    Reads CCN CSV files and indexes them into ChromaDB so agents can
    do semantic queries like:
      "what is the baseline carbon stock for mangrove in tropical regions?"
    and get real Smithsonian data back.
    """

    def __init__(self):
        self.processor = DocumentProcessor()
        self._loaded = False

    def load_all(self, force: bool = False, max_rows: Optional[int] = None) -> Dict[str, int]:
        """
        Load CCN synthesis files into ChromaDB.
        max_rows: optional cap per table for development; None loads the full library.
        """
        client = self.processor._get_client()
        ef = self.processor._get_embedding_function()

        # Check if already loaded
        if not force:
            try:
                col = client.get_collection(CCN_COLLECTION)
                if col.count() > 0 and col.metadata and col.metadata.get("schema_version") == "2":
                    print(f"CCN already loaded ({col.count()} entries)")
                    self._loaded = True
                    return {"status": "already_loaded", "count": col.count()}
            except Exception:
                pass

        # Create / reset collection
        try:
            client.delete_collection(CCN_COLLECTION)
        except Exception:
            pass

        kwargs = {"name": CCN_COLLECTION,
                  "metadata": {"source": "Smithsonian CCN Data Library v1.7.0",
                               "schema_version": "2"}}
        if ef:
            kwargs["embedding_function"] = ef
        collection = client.get_or_create_collection(**kwargs)

        stats = {}
        stats.update(self._load_sites(collection, max_rows))
        stats.update(self._load_cores(collection, max_rows))
        stats.update(self._load_species(collection, max_rows))
        stats.update(self._load_depthseries(collection, max_rows))

        total = sum(v for v in stats.values() if isinstance(v, int))
        print(f"CCN loaded: {total} entries")
        self._loaded = True
        return stats

    # ── Loaders ──────────────────────────────────────────────────────────────

    def _load_sites(self, collection, max_rows: Optional[int] = None) -> Dict[str, int]:
        path = os.path.join(CCN_DATA_DIR, "CCN_sites.csv")
        if not os.path.exists(path):
            return {"sites": 0}

        docs, ids, metas, count = [], [], [], 0
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                if max_rows is not None and i >= max_rows:
                    break
                site_id  = row.get("site_id", f"site_{i}")
                habitat  = row.get("habitat", "unknown")
                country  = row.get("country", "unknown")
                lat      = row.get("site_latitude_max", row.get("latitude", ""))
                lon      = row.get("site_longitude_max", row.get("longitude", ""))
                salinity = row.get("salinity_class", "")

                text = (
                    f"CCN Site {site_id}: habitat={habitat}, country={country}, "
                    f"location=({lat},{lon}), salinity={salinity}."
                ).strip()

                docs.append(text)
                ids.append(f"site_{site_id}_{i}")
                metas.append({"source":"CCN_sites","habitat":habitat,"country":country})
                count += 1

                if len(docs) >= 100:
                    collection.add(documents=docs, ids=ids, metadatas=metas)
                    docs, ids, metas = [], [], []

        if docs:
            collection.add(documents=docs, ids=ids, metadatas=metas)
        return {"sites": count}

    def _load_cores(self, collection, max_rows: Optional[int] = None) -> Dict[str, int]:
        path = os.path.join(CCN_DATA_DIR, "CCN_cores.csv")
        if not os.path.exists(path):
            return {"cores": 0}

        docs, ids, metas, count = [], [], [], 0
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                if max_rows is not None and i >= max_rows:
                    break
                core_id = row.get("core_id", f"core_{i}")
                habitat = row.get("habitat", "unknown")
                country = row.get("country", "unknown")
                lat     = row.get("latitude", "")
                lon     = row.get("longitude", "")
                year    = row.get("year", "")

                text = (
                    f"CCN Core {core_id}: habitat={habitat}, country={country}, "
                    f"location=({lat},{lon}), year={year}."
                ).strip()

                docs.append(text)
                ids.append(f"core_{core_id}_{i}")
                metas.append({"source":"CCN_cores","habitat":habitat,"country":country,"year":year})
                count += 1

                if len(docs) >= 100:
                    collection.add(documents=docs, ids=ids, metadatas=metas)
                    docs, ids, metas = [], [], []

        if docs:
            collection.add(documents=docs, ids=ids, metadatas=metas)
        return {"cores": count}

    def _load_species(self, collection, max_rows: Optional[int] = None) -> Dict[str, int]:
        path = os.path.join(CCN_DATA_DIR, "CCN_species.csv")
        if not os.path.exists(path):
            return {"species": 0}

        docs, ids, metas, count = [], [], [], 0
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                if max_rows is not None and i >= max_rows:
                    break
                core_id = row.get("core_id", f"sp_{i}")
                species = row.get("species_code", "")
                cover   = row.get("percent_cover", "")
                growth  = row.get("growth_form", "")

                text = (
                    f"CCN Species at {core_id}: species={species}, "
                    f"growth={growth}, cover={cover}%."
                ).strip()

                docs.append(text)
                ids.append(f"species_{core_id}_{i}")
                metas.append({"source":"CCN_species","species":species,"core_id":core_id})
                count += 1

                if len(docs) >= 100:
                    collection.add(documents=docs, ids=ids, metadatas=metas)
                    docs, ids, metas = [], [], []

        if docs:
            collection.add(documents=docs, ids=ids, metadatas=metas)
        return {"species": count}

    @staticmethod
    def _value(row: Dict[str, str], key: str) -> str:
        value = (row.get(key) or "").strip().strip('"')
        return "" if value.upper() in {"NA", "N/A", "NULL"} else value

    @staticmethod
    def _number(value: str) -> Optional[float]:
        try:
            number = float(value)
            return number if math.isfinite(number) else None
        except (TypeError, ValueError):
            return None

    def _load_depthseries(self, collection, max_rows: Optional[int] = None) -> Dict[str, int]:
        """Index measured core depth intervals with study/core provenance."""
        depth_path = os.path.join(CCN_DATA_DIR, "CCN_depthseries.csv")
        core_path = os.path.join(CCN_DATA_DIR, "CCN_cores.csv")
        if not os.path.exists(depth_path) or not os.path.exists(core_path):
            return {"depthseries": 0, "depthseries_stock_intervals": 0}

        cores = {}
        with open(core_path, newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                key = (self._value(row, "study_id"), self._value(row, "site_id"),
                       self._value(row, "core_id"))
                cores[key] = row

        count = stock_count = 0
        docs, ids, metas = [], [], []
        with open(depth_path, newline="", encoding="utf-8-sig") as f:
            for i, row in enumerate(csv.DictReader(f)):
                if max_rows is not None and i >= max_rows:
                    break
                study = self._value(row, "study_id")
                site = self._value(row, "site_id")
                core_id = self._value(row, "core_id")
                core = cores.get((study, site, core_id), {})
                habitat = self._value(core, "habitat") or "unknown"
                country = self._value(core, "country") or "unknown"
                depth_min = self._number(self._value(row, "depth_min"))
                depth_max = self._number(self._value(row, "depth_max"))
                bulk_density = self._number(self._value(row, "dry_bulk_density"))
                carbon_fraction = self._number(self._value(row, "fraction_carbon"))

                # Calculate only the measured interval when direct carbon fraction,
                # bulk density, and interval thickness are all available.
                stock = None
                if (depth_min is not None and depth_max is not None and depth_max > depth_min
                        and bulk_density is not None and bulk_density >= 0
                        and carbon_fraction is not None and 0 <= carbon_fraction <= 1):
                    stock = (depth_max - depth_min) * bulk_density * carbon_fraction * 100.0
                    stock_count += 1

                fields = [
                    f"study={study}", f"site={site}", f"core={core_id}",
                    f"habitat={habitat}", f"country={country}",
                    f"sampling_year={self._value(core, 'year') or 'unknown'}",
                    f"depth_interval_cm={depth_min if depth_min is not None else 'unknown'}-"
                    f"{depth_max if depth_max is not None else 'unknown'}",
                    f"dry_bulk_density_g_cm3={bulk_density if bulk_density is not None else 'not reported'}",
                    f"carbon_fraction={carbon_fraction if carbon_fraction is not None else 'not reported'}",
                    f"organic_matter_fraction={self._value(row, 'fraction_organic_matter') or 'not reported'}",
                ]
                if stock is not None:
                    fields.append(f"measured_interval_carbon_stock_MgC_ha={stock:.6g}")
                text = "CCN measured soil-core depth interval: " + "; ".join(fields) + "."
                docs.append(text)
                ids.append(f"ccn_depth_{study}_{site}_{core_id}_{i}"[:512])
                meta = {"source": "CCN_depthseries", "study_id": study or "unknown",
                        "site_id": site or "unknown", "core_id": core_id or "unknown",
                        "habitat": habitat, "country": country, "row_index": i}
                if stock is not None:
                    meta["interval_stock_mg_c_ha"] = stock
                metas.append(meta)
                count += 1
                if len(docs) >= 100:
                    collection.add(documents=docs, ids=ids, metadatas=metas)
                    docs, ids, metas = [], [], []
        if docs:
            collection.add(documents=docs, ids=ids, metadatas=metas)
        return {"depthseries": count, "depthseries_stock_intervals": stock_count}

    # ── Query Helper ─────────────────────────────────────────────────────────

    def query(self, question: str, n: int = 5) -> Dict[str, List]:
        """Ask a scientific question against the CCN knowledge base."""
        result = self.processor.query_knowledge_base(
            query=question, n_results=n, collection_name=CCN_COLLECTION
        )
        return {"documents": result.get("documents", []),
                "metadatas": result.get("metadatas", [])}


# Singleton
_loader: Optional[CCNKnowledgeLoader] = None

def get_ccn_loader() -> CCNKnowledgeLoader:
    global _loader
    if _loader is None:
        _loader = CCNKnowledgeLoader()
    return _loader
