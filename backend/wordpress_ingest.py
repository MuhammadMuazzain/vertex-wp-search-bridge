"""
WordPress-shaped content ingestion for Vertex AI Search (GCS + NDJSON import).

Simulates patterns a WordPress REST API + webhook integration would use.
"""
import json
import logging
import os
import re
import tempfile
import uuid
from html import unescape
from typing import Any, Dict, List, List

from pydantic import BaseModel, ConfigDict, Field

from datastore import import_documents_sample
from upload import upload_to_gcs
from wrapper import log_data

logger = logging.getLogger("vertex_ai_search")


class RenderedBlock(BaseModel):
    model_config = ConfigDict(extra="ignore")
    rendered: str = ""


class WordPressPostPayload(BaseModel):
    """Shape aligned with /wp-json/wp/v2/posts response fields."""

    model_config = ConfigDict(extra="ignore")
    id: int
    title: RenderedBlock
    content: RenderedBlock
    excerpt: RenderedBlock
    slug: str
    link: str
    date: str
    categories: List[int] = Field(default_factory=list)
    tags: List[int] = Field(default_factory=list)


def strip_html(html: str) -> str:
    """Remove HTML tags and collapse whitespace (plain text for indexing)."""
    if not html:
        return ""
    text = unescape(html)
    text = re.sub(r"<script[^>]*>[\s\S]*?</script>", "", text, flags=re.I)
    text = re.sub(r"<style[^>]*>[\s\S]*?</style>", "", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _safe_slug(slug: str, post_id: int) -> str:
    s = re.sub(r"[^\w\-.]+", "_", slug).strip("_")
    return s or f"post_{post_id}"


def _year_from_wp_date(date_str: str) -> str:
    if date_str and len(date_str) >= 4 and date_str[:4].isdigit():
        return date_str[:4]
    return ""


@log_data
def run_wordpress_ingest(payload: WordPressPostPayload) -> Dict[str, Any]:
    """
    Strip HTML, upload plain body to GCS, build NDJSON for Vertex import, run import.

    Returns the same shape as POST /datastore/import for consistency.
    """
    bucket_name = os.getenv("BUCKET_NAME")
    if not bucket_name:
        raise ValueError("BUCKET_NAME is not set")

    title_plain = strip_html(payload.title.rendered)
    content_plain = strip_html(payload.content.rendered)
    excerpt_plain = strip_html(payload.excerpt.rendered)

    body_for_index = f"{title_plain}\n\n{content_plain}".strip()
    if not body_for_index:
        body_for_index = excerpt_plain or title_plain or f"post-{payload.id}"

    safe_slug = _safe_slug(payload.slug, payload.id)
    gcs_txt_path = f"wordpress/posts/{safe_slug}-{payload.id}.txt"
    txt_bytes = body_for_index.encode("utf-8")

    txt_handle = tempfile.SpooledTemporaryFile(max_size=len(txt_bytes) + 1)
    try:
        txt_handle.write(txt_bytes)
        txt_handle.seek(0)
        text_public_url = upload_to_gcs(
            txt_handle, gcs_txt_path, content_type="text/plain; charset=utf-8"
        )
    finally:
        txt_handle.close()

    full_gcs_path = f"gs://{bucket_name}/{gcs_txt_path}"

    categories_str = ",".join(str(c) for c in payload.categories)
    tags_str = ",".join(str(t) for t in payload.tags)
    year_str = _year_from_wp_date(payload.date)

    doc_data: Dict[str, Any] = {
        "id": f"wp-post-{payload.id}",
        "structData": {
            "title": title_plain,
            "description": excerpt_plain,
            "slug": payload.slug,
            "canonical_url": payload.link,
            "date": payload.date,
            "year": year_str,
            "category": "wordpress",
            "tenant": "wordpress",
            "categories": categories_str,
            "tags": tags_str,
        },
        "content": {"mimeType": "text/plain", "uri": full_gcs_path},
    }

    ndjson_name = f"wp-{safe_slug}-{payload.id}-{uuid.uuid4().hex[:8]}.json"
    tmp_dir = tempfile.gettempdir()
    ndjson_path = os.path.join(tmp_dir, ndjson_name)

    try:
        with open(ndjson_path, "w", encoding="utf-8") as f:
            json.dump(doc_data, f)

        with open(ndjson_path, "r", encoding="utf-8") as f:
            ndjson_public_url = upload_to_gcs(
                f,
                ndjson_name,
                content_type="application/json",
            )

        uploaded_ndjson_path = f"gs://{bucket_name}/{ndjson_name}"
        response = import_documents_sample(uploaded_ndjson_path)

        return {
            "status": "success",
            "data": ndjson_name,
            "url": ndjson_public_url,
            "datastore": response,
            "wordpress": {
                "post_id": payload.id,
                "slug": payload.slug,
                "gcs_document_uri": full_gcs_path,
                "text_public_url": text_public_url,
            },
        }
    finally:
        if os.path.isfile(ndjson_path):
            try:
                os.remove(ndjson_path)
            except OSError:
                logger.exception("Could not remove temp NDJSON %s", ndjson_path)


def wordpress_payload_from_webhook(body: Dict[str, Any]) -> WordPressPostPayload:
    """
    Normalize webhook payloads: accepts the REST post object or {\"post\": {...}}.
    """
    if not isinstance(body, dict):
        raise ValueError("JSON object required")
    if "post" in body and isinstance(body["post"], dict):
        return WordPressPostPayload(**body["post"])
    return WordPressPostPayload(**body)
