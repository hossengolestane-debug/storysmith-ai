import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, type Project } from "../api";
import { copy, type Lang } from "../i18n";

export function HomePage({ lang }: { lang: Lang }) {
  const t = copy[lang];
  const [projects, setProjects] = useState<Project[]>([]);
  const [error, setError] = useState<string | null>(null);
  const nav = useNavigate();

  useEffect(() => {
    api.projects().then(setProjects).catch((e) => setError(String(e.message || e)));
  }, []);

  return (
    <main className="page">
      <div className="page-narrow">
        <h1 className="h1">{t.myBooks}</h1>
        <p className="lede">
          A local novel studio. Plan the bible, keep character voice honest, write long manuscripts,
          and let a local model help — without sending your book anywhere.
        </p>
        <div className="banner" style={{ marginTop: 18 }}>
          {t.privacy}. Point StorySmith at Ollama on this machine. No paid cloud API is required.
        </div>
        {error && <p className="warn">Backend unavailable. Start the local service, then refresh. {error}</p>}
        <div className="grid-books">
          <button className="new-card" onClick={() => nav("/new")}>
            + {t.newBook}
          </button>
          {projects.map((p) => (
            <Link key={p.id} to={`/book/${p.id}`} className="book-card">
              <div className="meta">{p.genre || "—"} · {(p.language || "en").toUpperCase()}</div>
              <h3>{p.title}</h3>
              <div className="meta">
                {(p.word_count || 0).toLocaleString()} {t.words} · {p.chapter_count || 0} {t.chapters}
              </div>
              {p.working_title && p.working_title !== p.title && <div className="meta">{p.working_title}</div>}
            </Link>
          ))}
        </div>
      </div>
    </main>
  );
}
