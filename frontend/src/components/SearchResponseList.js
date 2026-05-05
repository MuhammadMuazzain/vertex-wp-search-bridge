import parse from "html-react-parser";

/**
 * Canonical URL permalink line (WP-style) under the result title.
 */
function getSlugAndCanonicalLink(item) {
  const slug = item.slug || "";
  const canonical = item.canonical_url || "";
  const linkText = slug || canonical;
  if (!linkText && !canonical) return null;

  return (
    <div className="text-sm text-slate-600 mt-1 space-y-0.5">
      {slug ? <div className="font-mono text-xs text-slate-500">Slug: {slug}</div> : null}
      {canonical ? (
        <div>
          <a
            href={canonical}
            className="text-sky-700 hover:underline break-all"
            target="_blank"
            rel="noopener noreferrer">
            {canonical}
          </a>
        </div>
      ) : null}
    </div>
  );
}

/**
 * SEO-style title plus permalink line.
 */
function getResultTitleSection(item) {
  const structuredTitle = item.document?.structData?.title;
  let title =
    typeof item.title === "string"
      ? item.title
      : item.title !== undefined && item.title !== null
        ? String(item.title)
        : structuredTitle !== undefined && structuredTitle !== null
          ? String(structuredTitle)
          : "";

  if (typeof title !== "string") title = String(title ?? "");

  if (title.includes("docs/")) {
    const parts = title.split("/");
    title = parts[1] || title;
  }

  return (
    <div className="mb-3">
      <h3 className="text-md font-medium text-sky-900">{title || "Untitled"}</h3>
      {getSlugAndCanonicalLink(item)}
    </div>
  );
}

/**
 * Renders a single response item from the search results.
 *
 * @param {object} props The props object containing the response data.
 * @param {object} props.response The search response object.
 * @returns {JSX.Element} The JSX element representing the response item.
 */
const ResponseItem = (props) => {
  console.log("API pass as props", props.response);
  return (
    <div className="bg-gray rounded-md p-4 w-full mb-8">
      <div className="flex-col overflow-y-auto items-center justify-center">
        {props.response.results &&
          props.response.results.map((item) => {
            return getItem(item, props.response);
          })}
      </div>
    </div>
  );
};

/**
 * Renders a single item from the search results.
 *
 * @param {object} item The search result item.
 * @param {object} response The search response object.
 * @returns {JSX.Element} The JSX element representing the item.
 */
function getItem(item, response) {
  const snippets = item.document?.derivedStructData?.snippets;
  const extractiveAnswers =
    item.document?.derivedStructData?.extractive_answers ||
    item.document?.derivedStructData?.extractiveAnswers;
  const extractiveSegments =
    item.document?.derivedStructData?.extractive_segments ||
    item.document?.derivedStructData?.extractiveSegments;

  const refs =
    response.summary?.summaryWithMetadata?.references?.[0]?.chunkContents ||
    [];

  return (
    <div className="block bg-white rounded-md p-4 w-full mb-8">
      {getResultTitleSection(item)}
      {refs?.length ? getReferences(refs) : null}
      {getSnippets(snippets)}
      {getExtractiveAnswer(extractiveAnswers)}
      {getExtractiveSegments(extractiveSegments)}
    </div>
  );
}

/**
 * Renders the references from the search response.
 *
 * @param {array} referenceItems The array of reference items.
 * @returns {JSX.Element} The JSX element representing the references.
 */
function getReferences(referenceItems) {
  return (
    <div className="block mt-2 mb-2">
      <h1 className="text-md font-bold">References</h1>
      <div className="block ">
        {referenceItems &&
          referenceItems.map((item, idx) => {
            return (
              <div className="block mb-2" key={idx}>
                <h1 className="text-xs font-medium text-violet-900">
                  page {item.pageIdentifier ?? item.pageNumber}
                </h1>
                <h1 className="text-sm">{item.content}</h1>
              </div>
            );
          })}
      </div>
    </div>
  );
}

/**
 * Renders the snippets from the search response.
 *
 * @param {array} snippetItems The array of snippet items.
 * @returns {JSX.Element} The JSX element representing the snippets.
 */
function getSnippets(snippetItems) {
  if (!snippetItems || !snippetItems.length) return null;
  return (
    <div className="block mt-2 mb-2">
      <h1 className="text-md font-bold">Snippets</h1>
      {snippetItems.map((snippetItem, idx) => {
        return (
          <div className="block mb-2" key={idx}>
            <h1 className="text-sm prose">{parse(snippetItem.snippet)}</h1>
          </div>
        );
      })}
    </div>
  );
}

/**
 * Renders the extractive answers from the search response.
 *
 * @param {array} extractiveAnswerItems The array of extractive answer items.
 * @returns {JSX.Element} The JSX element representing the extractive answers.
 */
function getExtractiveAnswer(extractiveAnswerItems) {
  if (!extractiveAnswerItems || !extractiveAnswerItems.length) return null;
  return (
    <div className="block mt-2 mb-2">
      <h1 className="text-md font-bold">Extractive Answers</h1>
      <div className="block mb-2">
        {extractiveAnswerItems.map((item, idx) => {
          return (
            <div className="block" key={idx}>
              <h1 className="text-xs font-medium text-orange-700">
                page {item.pageNumber ?? item.pageIdentifier}
              </h1>
              <h1 className="text-sm">{item.content}</h1>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/**
 * Renders the extractive segments from the search response.
 *
 * @param {array} extractiveSegmentItems The array of extractive segment items.
 * @returns {JSX.Element} The JSX element representing the extractive segments.
 */
function getExtractiveSegments(extractiveSegmentItems) {
  if (!extractiveSegmentItems || !extractiveSegmentItems.length) return null;
  return (
    <div className="block mt-2 mb-2">
      <h1 className="text-md font-bold">Extractive Segments</h1>
      <div className="block mb-2">
        {extractiveSegmentItems.map((item, idx) => {
          const rs = Number(item.relevanceScore);
          const scoreDisp = Number.isFinite(rs) ? rs.toFixed(2) : "";
          return (
            <div className="block mb-2" key={idx}>
              <div className="flex justify-between">
                <h1 className="text-xs font-medium text-orange-700">
                  page {item.pageNumber}
                </h1>
                {scoreDisp ? (
                  <h1 className="text-xs font-medium text-green-800">
                    relevance score: {scoreDisp}
                  </h1>
                ) : null}
              </div>
              <h1 className="text-sm">{item.content}</h1>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default ResponseItem;
