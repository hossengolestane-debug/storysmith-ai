import { diffWords } from "diff";

type Props = {
  original: string;
  revised: string;
  onAccept: () => void;
  onReject: () => void;
  onAcceptSelected: (text: string) => void;
};

export function DiffReview({ original, revised, onAccept, onReject, onAcceptSelected }: Props) {
  const parts = diffWords(strip(original), strip(revised));
  const selected = parts
    .filter((p) => !p.removed)
    .map((p) => p.value)
    .join("");

  return (
    <div>
      <div className="diff">
        <div className="diff-col">
          <div className="meta">Original</div>
          {parts.map((p, i) =>
            p.added ? null : (
              <span key={i} className={p.removed ? "del" : ""}>
                {p.value}
              </span>
            ),
          )}
        </div>
        <div className="diff-col">
          <div className="meta">Revised</div>
          {parts.map((p, i) =>
            p.removed ? null : (
              <span key={i} className={p.added ? "ins" : ""}>
                {p.value}
              </span>
            ),
          )}
        </div>
      </div>
      <div className="row-actions" style={{ marginTop: 12 }}>
        <button className="btn btn-primary" onClick={onAccept}>Accept</button>
        <button className="btn" onClick={onReject}>Reject</button>
        <button className="btn" onClick={() => onAcceptSelected(selected)}>Accept selected (keep additions)</button>
      </div>
      <p className="meta">StorySmith never overwrites silently. Accepting writes a version you can restore.</p>
    </div>
  );
}

function strip(html: string) {
  return html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
}
