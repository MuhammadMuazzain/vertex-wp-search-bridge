from typing import Any, Dict

import logging
import os
from google.api_core.client_options import ClientOptions
from google.cloud import discoveryengine_v1 as discoveryengine
from google.protobuf.json_format import MessageToDict


PROJECT_ID = os.getenv("PROJECT_ID")
LOCATION = os.getenv("LOCATION")
AGENT_APPLICATION_ID = os.getenv("AGENT_APPLICATION_ID")

logger = logging.getLogger("vertex_ai_search")


def _enrich_results_for_wordpress_and_seo(
    raw_response: Dict[str, Any],
    search_query: str,
) -> Dict[str, Any]:
    """
    Add GA4/meta blocks and flatten SEO-safe fields onto each SearchResult dict.
    Preserves legacy Discovery Engine fields for existing clients.
    """
    results = raw_response.get("results") or []

    meta = {
        "query": search_query,
        "result_count": len(results),
        "search_type": "vertex_ai_semantic",
    }

    ga4_event = {
        "name": "search",
        "params": {
            "search_term": search_query,
            "results_count": len(results),
            "engagement_type": "ai_semantic",
        },
    }

    for item in results:
        doc = item.get("document") or {}
        sd = doc.get("structData") or {}
        slug = sd.get("slug") or ""
        canonical_url = (
            sd.get("canonical_url")
            or sd.get("canonicalUrl")
            or sd.get("link")
            or ""
        )
        title = sd.get("title") or ""
        excerpt_val = sd.get("description") or sd.get("excerpt") or ""
        date_val = sd.get("date") or sd.get("year") or ""

        item["slug"] = slug
        item["canonical_url"] = canonical_url if isinstance(canonical_url, str) else str(canonical_url)
        item["title"] = title if isinstance(title, str) else str(title)
        item["excerpt"] = excerpt_val if isinstance(excerpt_val, str) else str(excerpt_val)
        item["date"] = date_val if isinstance(date_val, str) else str(date_val)

    raw_response["meta"] = meta
    raw_response["ga4_event"] = ga4_event
    return raw_response


def search_discovery_engine(
    search_query: str,
    location: str = "global",
    summary_result_count: int = 5,
    page_size: int = 100,
    max_snippet_count: int = 5,
    include_citations: bool = True,
    use_semantic_chunks: bool = True,
    max_extractive_answer_count: int = 5,
    max_extractive_segment_count: int = 5,
) -> Dict[str, Any]:
    """
    Searches the Discovery Engine for documents matching the provided query.

    Args:
        search_query (str): The search query to use.
        location (str, optional): The location of the Discovery Engine instance. Defaults to "global".
        summary_result_count (int, optional): The number of summary results to return. Defaults to 5.
        page_size (int, optional): The maximum number of results to return per page. Defaults to 100.
        max_snippet_count (int, optional): The maximum number of snippets to return per result. Defaults to 5.
        include_citations (bool, optional): Whether to include citations in the search results. Defaults to True.
        use_semantic_chunks (bool, optional): Whether to use semantic chunks for search. Defaults to True.
        max_extractive_answer_count (int, optional): The maximum number of extractive answers to return per result. Defaults to 5.
        max_extractive_segment_count (int, optional): The maximum number of extractive segments to return per result. Defaults to 5.

    Returns:
        Dict containing Discovery Engine payload plus meta, ga4_event, and flattened SEO fields per result.
    """
    client_options = (
        ClientOptions(
            api_endpoint=f"{LOCATION}-discoveryengine.googleapis.com")
        if location != "global"
        else None
    )

    client = discoveryengine.SearchServiceClient(client_options=client_options)

    serving_config = (
        f"projects/{PROJECT_ID}/locations/{LOCATION}/collections/default_collection/"
        f"engines/{AGENT_APPLICATION_ID}/servingConfigs/default_config"
    )

    content_search_spec = discoveryengine.SearchRequest.ContentSearchSpec(
        snippet_spec=discoveryengine.SearchRequest.ContentSearchSpec.SnippetSpec(
            return_snippet=True,
            max_snippet_count=max_snippet_count
        ),
        extractive_content_spec=discoveryengine.SearchRequest.ContentSearchSpec.ExtractiveContentSpec(
            max_extractive_answer_count=max_extractive_answer_count,
            max_extractive_segment_count=max_extractive_segment_count,
            return_extractive_segment_score=True,
        ),
        summary_spec=discoveryengine.SearchRequest.ContentSearchSpec.SummarySpec(
            summary_result_count=summary_result_count,
            include_citations=include_citations,
            ignore_adversarial_query=True,
            use_semantic_chunks=use_semantic_chunks,
            model_spec=discoveryengine.SearchRequest.ContentSearchSpec.SummarySpec.ModelSpec(
                version="stable",
            ),
        ),
    )

    request = discoveryengine.SearchRequest(
        serving_config=serving_config,
        query=search_query,
        content_search_spec=content_search_spec,
        page_size=page_size,
        query_expansion_spec=discoveryengine.SearchRequest.QueryExpansionSpec(
            condition=discoveryengine.SearchRequest.QueryExpansionSpec.Condition.AUTO,
        ),
        spell_correction_spec=discoveryengine.SearchRequest.SpellCorrectionSpec(
            mode=discoveryengine.SearchRequest.SpellCorrectionSpec.Mode.AUTO
        ),
    )

    response = client.search(request)
    raw = MessageToDict(response._pb)
    enriched = _enrich_results_for_wordpress_and_seo(raw, search_query)
    logger.info(enriched)
    return enriched
