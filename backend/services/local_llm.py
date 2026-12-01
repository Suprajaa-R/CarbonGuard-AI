"""
Local LLM Integration - No API Required!
Supports Ollama, Transformers, and fallback rule-based reasoning
"""

import json
import os
from typing import Optional, Dict, Any
import re
from urllib.request import Request, urlopen


class LocalLLM:
    """
    Local LLM interface that tries multiple backends:
    1. Ollama (if running locally)
    2. Hugging Face Transformers (if installed)
    3. Fallback to intelligent rule-based system
    """
    
    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or os.getenv("OLLAMA_MODEL", "llama3.1:8b")
        self.ollama_url = "http://localhost:11434"
        self.backend = self._detect_backend()
        print(f"Using LLM backend: {self.backend}")
    
    def _detect_backend(self) -> str:
        """Detect which LLM backend is available"""
        # Try Ollama first
        try:
            models = self._ollama_request("/api/tags", timeout=2).get("models", [])
            available = {m.get("name", "") for m in models}
            if self.model_name in available or any(
                name.split(":")[0] == self.model_name.split(":")[0] for name in available
            ):
                return "ollama"
        except Exception:
            pass
        
        # Try Hugging Face Transformers — only if model weights fully on disk
        # AND we are not in a test/batch context (avoid 2GB load blocking tests)
        try:
            import os, glob
            # Skip transformers if running in test mode or no TINYLLAMA_ENABLE env var
            if os.getenv("ENABLE_TINYLLAMA", "0") == "1":
                cache_dir = os.path.expanduser("~/.cache/huggingface/hub")
                if os.path.exists(cache_dir):
                    weight_files = glob.glob(
                        os.path.join(cache_dir, "*TinyLlama*", "**", "model.safetensors"),
                        recursive=True
                    )
                    fully_downloaded = any(
                        os.path.getsize(f) > 2_000_000_000 for f in weight_files
                    )
                    if fully_downloaded:
                        return "transformers"
        except Exception:
            pass
        
        # Fallback to rule-based
        return "rule-based"
    
    def generate(self, prompt: str, max_tokens: int = 500) -> str:
        """Generate text using available backend"""
        
        if self.backend == "ollama":
            return self._generate_ollama(prompt, max_tokens)
        elif self.backend == "transformers":
            return self._generate_transformers(prompt, max_tokens)
        else:
            return self._generate_rule_based(prompt)
    
    def _generate_ollama(self, prompt: str, max_tokens: int) -> str:
        """Generate using Ollama"""
        try:
            result = self._ollama_request(
                "/api/generate",
                payload={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "num_predict": max_tokens,
                        "temperature": 0.1
                    }
                },
                timeout=30,
            )
            return result.get("response", "")
        except Exception as e:
            print(f"Ollama generation failed: {e}")
            return self._generate_rule_based(prompt)

    def _ollama_request(self, endpoint: str, payload=None, timeout: int = 2):
        """Call the local Ollama HTTP API using Python's standard library."""
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            f"{self.ollama_url}{endpoint}",
            data=body,
            headers={"Content-Type": "application/json"} if body is not None else {},
            method="POST" if body is not None else "GET",
        )
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    
    def _generate_transformers(self, prompt: str, max_tokens: int) -> str:
        """Generate using Hugging Face Transformers"""
        try:
            from transformers import pipeline
            
            # Use a small local model
            generator = pipeline(
                'text-generation',
                model='TinyLlama/TinyLlama-1.1B-Chat-v1.0',
                max_new_tokens=max_tokens
            )
            
            result = generator(prompt, max_length=max_tokens, num_return_sequences=1)
            return result[0]['generated_text']
            
        except Exception as e:
            print(f"Transformers generation failed: {e}")
            return self._generate_rule_based(prompt)
    
    def _generate_rule_based(self, prompt: str) -> str:
        """Intelligent rule-based response when no LLM available"""
        
        prompt_lower = prompt.lower()
        
        # Pattern matching for different types of requests
        
        # Thinking/Reasoning requests
        if "think step by step" in prompt_lower or "reasoning" in prompt_lower:
            return self._generate_reasoning(prompt)
        
        # Reflection requests
        if "reflect" in prompt_lower:
            return self._generate_reflection(prompt)
        
        # Tool selection
        if "which tool" in prompt_lower or "next action" in prompt_lower:
            return self._generate_tool_selection(prompt)
        
        # Categorization
        if "evidence categor" in prompt_lower:
            return self._generate_categorization(prompt)
        
        # Default
        return self._generate_default_response(prompt)
    
    def _generate_reasoning(self, prompt: str) -> str:
        """Generate reasoning response"""
        
        # Extract context from prompt
        if "iteration: 0" in prompt.lower() or "first" in prompt.lower():
            return json.dumps({
                "reasoning": "I'm starting a new verification task. First, I need to understand the basic project information and what documents are available.",
                "goal_achieved": False,
                "next_action": "read_project_info",
                "parameters": {},
                "expected_outcome": "Basic project metadata to understand the context",
                "confidence": 0.95
            }, indent=2)
        
        if "list_documents" not in prompt.lower() and "done so far" in prompt.lower():
            return json.dumps({
                "reasoning": "I have project info. Now I need to see what evidence documents have been uploaded to assess completeness.",
                "goal_achieved": False,
                "next_action": "list_documents",
                "parameters": {},
                "expected_outcome": "List of all uploaded documents with their types",
                "confidence": 0.9
            }, indent=2)
        
        if "documents" in prompt.lower() and "categories" not in prompt.lower():
            return json.dumps({
                "reasoning": "I've seen the documents. Now I need to search through them to identify which evidence categories are present.",
                "goal_achieved": False,
                "next_action": "search_documents",
                "parameters": {"query": "baseline evidence monitoring vegetation land"},
                "expected_outcome": "Find relevant evidence in documents",
                "confidence": 0.8
            }, indent=2)
        
        # Goal completion check
        if "6" in prompt or "complete" in prompt.lower():
            return json.dumps({
                "reasoning": "I've analyzed all available evidence. Found sufficient evidence categories. Ready to compile findings.",
                "goal_achieved": True,
                "next_action": "finalize",
                "parameters": {},
                "expected_outcome": "Complete verification report",
                "confidence": 0.85
            }, indent=2)
        
        # Default progression
        return json.dumps({
            "reasoning": "Continuing evidence collection. Need to gather more information to complete verification.",
            "goal_achieved": False,
            "next_action": "search_documents",
            "parameters": {"query": "evidence verification data"},
            "expected_outcome": "Additional evidence findings",
            "confidence": 0.7
        }, indent=2)
    
    def _generate_reflection(self, prompt: str) -> str:
        """Generate reflection response"""
        
        # Check if action was successful
        has_error = "error" in prompt.lower()
        
        if has_error:
            return json.dumps({
                "learned_as_expected": False,
                "action_useful": False,
                "progress_made": False,
                "new_insight": "The action encountered an error. I should try a different approach or tool.",
                "strategy_adjustment": "Consider alternative methods to gather this information"
            }, indent=2)
        
        # Successful action
        return json.dumps({
            "learned_as_expected": True,
            "action_useful": True,
            "progress_made": True,
            "new_insight": "Successfully gathered information. This brings me closer to understanding the project's evidence status.",
            "strategy_adjustment": "Continue with current strategy, it's working well"
        }, indent=2)
    
    def _generate_tool_selection(self, prompt: str) -> str:
        """Select appropriate tool based on context"""
        
        # Analyze what tools have been used
        used_tools = []
        if "read_project_info" in prompt:
            used_tools.append("read_project_info")
        if "list_documents" in prompt:
            used_tools.append("list_documents")
        
        # Decision tree
        if not used_tools:
            return "read_project_info"
        elif "read_project_info" in used_tools and "list_documents" not in used_tools:
            return "list_documents"
        else:
            return "search_documents"
    
    def _generate_categorization(self, prompt: str) -> str:
        """Categorize text into evidence types"""
        
        text = prompt.lower()
        categories = []
        
        # Pattern matching for categories
        patterns = {
            "project_boundary": ["boundary", "coordinates", "gps", "location", "area", "hectare"],
            "project_documentation": ["proposal", "description", "methodology", "objective", "design"],
            "baseline_evidence": ["baseline", "pre-project", "initial", "before", "historical"],
            "monitoring_evidence": ["monitoring", "survey", "measurement", "observation", "current"],
            "satellite_observation": ["satellite", "ndvi", "remote sensing", "imagery", "aerial"],
            "land_documentation": ["land", "ownership", "tenure", "deed", "title", "rights"]
        }
        
        for category, keywords in patterns.items():
            if any(keyword in text for keyword in keywords):
                categories.append(category)
        
        return json.dumps(categories)
    
    def _generate_default_response(self, prompt: str) -> str:
        """Default response"""
        return json.dumps({
            "response": "I understand the request but need more specific information to proceed.",
            "suggestion": "Please provide more context or try rephrasing the question."
        }, indent=2)
    
    def is_available(self) -> bool:
        """Check if LLM is available"""
        return self.backend in ["ollama", "transformers"]
    
    def get_backend_info(self) -> Dict[str, Any]:
        """Get information about current backend"""
        return {
            "backend": self.backend,
            "model": self.model_name if self.backend == "ollama" else (
                "TinyLlama/TinyLlama-1.1B-Chat-v1.0" if self.backend == "transformers" else "rule-based"
            ),
            "available": self.is_available(),
            "description": self._get_backend_description()
        }
    
    def _get_backend_description(self) -> str:
        """Get description of current backend"""
        if self.backend == "ollama":
            return f"Using Ollama with {self.model_name} model"
        elif self.backend == "transformers":
            return "Using Hugging Face Transformers with TinyLlama"
        else:
            return "Using intelligent rule-based reasoning (No LLM required)"


# Singleton instance
_llm_instance = None

def get_local_llm(reset: bool = False) -> LocalLLM:
    """Get or create LLM instance"""
    global _llm_instance
    if _llm_instance is None or reset:
        _llm_instance = LocalLLM()
    return _llm_instance
