/* eslint-disable no-lone-blocks */
import React from "react";
import "./App.css";
import SearchComponent from "./components/SearchComponent";
import ResponseItem from "./components/SearchResponseList";
import ParameterPanel from "./components/ParameterPanel";
import { SearchProvider, SearchContext } from "./context/SearchContext";

/**
 * The main application component.
 *
 * Renders the search bar, summary, and search results.
 *
 * @returns {JSX.Element} The JSX element representing the application.
 */
function App() {
  return (
    <SearchProvider>
      <div className="bg-gradient-to-r from-sky-500 to-indigo-500 min-h-screen flex flex-col items-center">
        <div className="w-full px-4 pt-16">
          <h1 className="text-2xl font-bold text-center text-white mb-6">
            Vertex AI Search Engine
          </h1>
          <div className="flex w-full flex-col items-stretch mb-8 ml-4 mr-4 max-w-4xl mx-auto">
            <SearchComponent />
            <SearchContext.Consumer>
              {({ searchResults }) => (
                <details className="mt-3 bg-white/90 rounded-md p-3 text-sm text-slate-800 shadow-sm">
                  <summary className="cursor-pointer font-medium outline-none select-none">
                    Analytics event (GA4 Measurement Protocol preview)
                  </summary>
                  <pre className="mt-3 text-xs whitespace-pre-wrap break-all max-h-64 overflow-auto bg-slate-50 rounded p-3 border border-slate-100">
                    {searchResults?.ga4_event != null
                      ? JSON.stringify(searchResults.ga4_event, null, 2)
                      : "Run a search to see the GA4 search event payload the WordPress integration would forward."}
                  </pre>
                </details>
              )}
            </SearchContext.Consumer>
          </div>

          <div className="bg-white rounded-md p-4 w-full mb-8">
            <div className="flex items-start">
              <img
                src="https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/google-gemini-icon.png"
                alt="gemini"
                className="w-6 h-6 mr-4"
              />
              <div className="block">
                <p className="text-xs">Summary</p>
                <SearchContext.Consumer>
                  {({ searchResults }) => (
                    <h1 className="text-xl font-medium text-start mb-6">
                      {searchResults && searchResults.summary
                        ? searchResults.summary.summaryText
                        : "Summary will appear here for your answers"}
                    </h1>
                  )}
                </SearchContext.Consumer>
              </div>
            </div>
          </div>
          <div className="flex items-baseline">
            <ParameterPanel />
            <SearchContext.Consumer>
              {({ searchResults }) => (
                <div className="flex w-3/4 flex-col space-y-4 overflow-y-auto">
                  <ResponseItem response={searchResults} />
                </div>
              )}
            </SearchContext.Consumer>
          </div>
        </div>
      </div>
    </SearchProvider>
  );
}

export default App;
