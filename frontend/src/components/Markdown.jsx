import ReactMarkdown from 'react-markdown';

// react-markdown builds React elements and ignores raw HTML by default, and we
// never use dangerouslySetInnerHTML, so a description can't inject script (D-14).
const SAFE_LINK = /^(https?:|mailto:)/i;

export default function Markdown({ children }) {
  return (
    <div className="markdown">
      <ReactMarkdown
        skipHtml
        urlTransform={(url) => (SAFE_LINK.test(url) ? url : '')}
        components={{ a: (props) => <a {...props} target="_blank" rel="noopener noreferrer" /> }}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}
