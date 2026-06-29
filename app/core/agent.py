import os
from typing import Dict, Any, List
import logging

logger = logging.getLogger("FileAssistantAgent")

class FileAssistantAgent:
    """Agent managing loaded file knowledge bases and responding to queries using Gemini API or intelligent analytical heuristics."""

    def __init__(self):
        self.knowledge_base: Dict[str, Dict[str, Any]] = {}
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()

    def add_document(self, file_id: str, metadata: Dict[str, Any], content: str):
        self.knowledge_base[file_id] = {
            "metadata": metadata,
            "content": content
        }

    def remove_document(self, file_id: str):
        if file_id in self.knowledge_base:
            del self.knowledge_base[file_id]

    def get_loaded_documents(self) -> List[Dict[str, Any]]:
        docs = []
        for file_id, data in self.knowledge_base.items():
            meta = data["metadata"]
            docs.append({
                "id": file_id,
                "filename": meta.get("filename"),
                "file_type": meta.get("file_type"),
                "file_size_bytes": meta.get("file_size_bytes"),
                "char_count": meta.get("char_count"),
                "summary_preview": meta.get("summary_preview"),
                "structured_info": meta.get("structured_info", {})
            })
        return docs

    def query(self, user_question: str, active_file_ids: List[str] = None) -> Dict[str, Any]:
        if not self.knowledge_base:
            return {
                "answer": "No files have been uploaded yet. Please upload PDF, DOCX, TXT, CSV, or Excel files to begin analysis.",
                "sources_used": []
            }

        # Filter active files
        target_files = {}
        if active_file_ids:
            for fid in active_file_ids:
                if fid in self.knowledge_base:
                    target_files[fid] = self.knowledge_base[fid]
        if not target_files:
            target_files = self.knowledge_base

        sources_used = [data["metadata"]["filename"] for data in target_files.values()]

        # Build combined context window
        context_blocks = []
        for fid, data in target_files.items():
            fname = data["metadata"]["filename"]
            ftype = data["metadata"]["file_type"]
            content = data["content"]
            # Truncate content per file if extremely large to fit within standard model context window comfortably
            max_char_per_file = 25000
            truncated_content = content[:max_char_per_file] + ("\n...[content truncated for brevity]" if len(content) > max_char_per_file else "")
            context_blocks.append(f"=== FILE: {fname} (Type: {ftype}) ===\n{truncated_content}\n")

        full_context = "\n".join(context_blocks)

        # Attempt to call Gemini API if key is available
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if api_key and api_key != "your_gemini_api_key_here":
            try:
                answer = self._query_gemini(api_key, user_question, full_context, sources_used)
                return {"answer": answer, "sources_used": sources_used, "engine": "Gemini AI"}
            except Exception as e:
                logger.warning(f"Gemini API query failed: {e}. Falling back to analytical engine.")

        # Fallback intelligent analytical response engine
        answer = self._fallback_analytical_query(user_question, target_files)
        return {"answer": answer, "sources_used": sources_used, "engine": "Autonomous Analytical Parser"}

    def _query_gemini(self, api_key: str, question: str, context: str, sources: List[str]) -> str:
        # Try importing google-genai SDK first, or fallback to google.generativeai
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            prompt = (
                f"You are an expert AI File Assistant Agent analyzing documents ({', '.join(sources)}).\n"
                f"Use the provided document contents below to answer the user's question accurately, thoroughly, and concisely.\n\n"
                f"DOCUMENT CONTEXT:\n{context}\n\n"
                f"USER QUESTION: {question}\n\n"
                f"Provide a structured markdown response with clear headings, bullet points, and analytical insights."
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            return response.text
        except ImportError:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            prompt = (
                f"You are an expert AI File Assistant Agent analyzing documents ({', '.join(sources)}).\n"
                f"Use the provided document contents below to answer the user's question accurately.\n\n"
                f"DOCUMENT CONTEXT:\n{context}\n\n"
                f"USER QUESTION: {question}"
            )
            response = model.generate_content(prompt)
            return response.text

    def _fallback_analytical_query(self, question: str, target_files: Dict[str, Dict[str, Any]]) -> str:
        q_lower = question.lower()
        response_lines = ["### Analytical Findings & Document Summary\n"]
        
        for fid, data in target_files.items():
            meta = data["metadata"]
            fname = meta["filename"]
            content = data["content"]
            
            response_lines.append(f"#### 📄 File: `{fname}` ({meta['file_type']})")
            response_lines.append(f"- **Size**: {meta['file_size_bytes']} bytes | **Characters**: {meta['char_count']}")
            
            if "structured_info" in meta and meta["structured_info"]:
                sinfo = meta["structured_info"]
                info_str = ", ".join([f"{k}: {v}" for k, v in sinfo.items() if not isinstance(v, (dict, list))])
                if info_str:
                    response_lines.append(f"- **Structure**: {info_str}")

            # Keyword search snippet extraction
            matching_snippets = []
            paragraphs = content.split("\n")
            for p in paragraphs:
                if any(word in p.lower() for word in q_lower.split() if len(word) > 3):
                    if len(p.strip()) > 10 and p.strip() not in matching_snippets:
                        matching_snippets.append(p.strip())
                    if len(matching_snippets) >= 4:
                        break

            if matching_snippets:
                response_lines.append("\n**Relevant Content Excerpts:**")
                for snip in matching_snippets:
                    response_lines.append(f"> {snip[:300]}...")
            else:
                response_lines.append(f"\n**Overview Preview:**\n> {meta['summary_preview']}")

            response_lines.append("\n" + "—"*30 + "\n")

        response_lines.append("\n> *Note: Set `GEMINI_API_KEY` in `.env` for deep AI synthesis and natural language reasoning.*")
        return "\n".join(response_lines)
