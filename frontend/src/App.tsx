import { useEffect, useRef, useState, type DragEvent, type FormEvent } from 'react';
import Result from './components/Result';
import { useTheme } from './hooks/useTheme';
import { ApiError, SAMPLE_URL, ask, upload, wake, type Answer } from './lib/api';

interface Mine { session: string; files: { name: string; pages: number }[] }

const KEPT = 'docsearch';
const MAX_MB = 10;
const SAMPLE = 'Generative AI Profile, by NIST';
const TRY = ['How much carbon can training a model emit?', 'Which fake picture moved the stock market?', 'Which company makes the safest chatbot?']; // The last one isn't in there, and it says so.

function kept(): Mine | undefined {
  try { return JSON.parse(localStorage.getItem(KEPT) ?? '') as Mine; } catch { return undefined; }
}

export default function App() {
  const [theme, toggleTheme] = useTheme();
  const [mine, setMine] = useState(kept);
  const [sample, setSample] = useState(!mine);
  const [question, setQuestion] = useState('');
  const [result, setResult] = useState<{ question: string; answer: Answer }>();
  const [busy, setBusy] = useState('');
  const [slow, setSlow] = useState(false);
  const [wrong, setWrong] = useState('');
  const [over, setOver] = useState(false);
  const urls = useRef<Record<string, string>>({}); // The files opened in this tab, so a page number can open the real page.
  const picker = useRef<HTMLInputElement>(null);

  useEffect(wake, []);
  useEffect(() => {
    if (mine) localStorage.setItem(KEPT, JSON.stringify(mine)); else localStorage.removeItem(KEPT);
  }, [mine]);
  useEffect(() => {
    setSlow(false);
    if (!busy) return;
    const timer = setTimeout(() => setSlow(true), 6000);
    return () => clearTimeout(timer);
  }, [busy]);

  const work = async (saying: string, job: () => Promise<void>) => {
    if (busy) return;
    setBusy(saying);
    setWrong('');
    try {
      await job();
    } catch (e) {
      setWrong(e instanceof ApiError ? e.message : "That didn't work. Try again.");
      if (e instanceof ApiError && e.gone) { setMine(undefined); setSample(true); }
    } finally {
      setBusy('');
    }
  };

  const add = (file?: File) => {
    if (!file) return;
    if (file.size > MAX_MB * 1024 * 1024) { setWrong(`That file is over ${MAX_MB} MB. Try a smaller one.`); return; }
    void work(`Reading ${file.name}`, async () => {
      const got = await upload(file, mine?.session);
      const before = got.session === mine?.session ? mine.files.filter((f) => f.name !== got.filename) : [];
      urls.current[got.filename] = URL.createObjectURL(file);
      setMine({ session: got.session, files: [...before, { name: got.filename, pages: got.pages }] });
      setSample(false);
      setResult(undefined);
    });
  };

  const put = (text: string) => {
    if (!text.trim()) return;
    setQuestion(text);
    void work('Looking through the pages', async () => {
      setResult(undefined);
      setResult({ question: text, answer: await ask(text, sample ? undefined : mine?.session) });
    });
  };

  const choose = (which: boolean) => { setSample(which); setResult(undefined); setWrong(''); };
  const drop = (e: DragEvent) => { e.preventDefault(); setOver(false); add(e.dataTransfer.files[0]); };
  const link = (name: string, page: number) => { const url = sample ? SAMPLE_URL : urls.current[name]; return url && `${url}#page=${page}`; };

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setOver(false); }}
      onDrop={drop}
      className={`flex min-h-screen flex-col ${over ? 'outline-dashed outline-4 -outline-offset-8 outline-deep' : ''}`}
    >
      <header className="mx-auto flex w-full max-w-3xl items-center justify-between px-5 py-5">
        <a href="/" className="font-page text-lg font-semibold">DocSearch</a>
        <button type="button" onClick={toggleTheme} className="plain py-2">{theme === 'dark' ? 'Light' : 'Dark'}</button>
      </header>

      <main className="mx-auto w-full max-w-3xl flex-grow px-5 pb-16 pt-6 sm:pt-12">
        <h1 className="text-balance font-page text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">Ask a PDF a question.</h1>
        <p className="mt-3 text-lg text-mute">The answer comes with the pages it was found on.</p>

        <section aria-label="Document" className="mt-8 flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-y border-line py-4">
          <div className="min-w-0">
            {sample
              ? <p><a href={SAMPLE_URL} target="_blank" rel="noopener" className="plain font-bold">{SAMPLE}</a>, 64 pages</p>
              : mine?.files.map((f) => <p key={f.name} className="truncate"><b>{f.name}</b>, {f.pages} {f.pages === 1 ? 'page' : 'pages'}</p>)}
            {mine && <button type="button" onClick={() => choose(!sample)} className="plain mt-1 text-mute">{sample ? 'Back to your PDF' : 'Use the sample'}</button>}
          </div>
          <button type="button" onClick={() => picker.current?.click()} disabled={!!busy} className="plain py-2 font-bold">{mine && !sample ? 'Add another PDF' : 'Use your own PDF'}</button>
          <input ref={picker} type="file" accept="application/pdf,.pdf" hidden aria-label="PDF file" onChange={(e) => { add(e.target.files?.[0]); e.target.value = ''; }} />
        </section>

        <form onSubmit={(e: FormEvent) => { e.preventDefault(); put(question); }} className="mt-8 flex flex-col gap-3 sm:flex-row">
          <label htmlFor="question" className="sr-only">Your question</label>
          <input
            id="question" value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={500} autoComplete="off" placeholder="Your question"
            className="min-w-0 flex-grow rounded-md border-2 border-line bg-sheet px-4 py-3 text-lg placeholder:text-mute focus:border-deep focus:outline-none"
          />
          <button type="submit" disabled={!!busy || !question.trim()} className="button">Ask</button>
        </form>

        {sample && !result && !busy && (
          <ul className="mt-5 space-y-1">
            {TRY.map((t) => <li key={t}><button type="button" onClick={() => put(t)} className="plain py-1.5 text-left">{t}</button></li>)}
          </ul>
        )}

        <div aria-live="polite" className="mt-8">
          {busy && <p>{busy}…{slow && <span className="block text-mute">The free server sleeps between visits. Waking it can take a minute.</span>}</p>}
          {wrong && <p role="alert" className="font-bold text-wrong">{wrong}</p>}
          {result && !busy && <Result {...result} link={link} many={!sample && (mine?.files.length ?? 0) > 1} />}
        </div>
      </main>

      <footer className="mx-auto w-full max-w-3xl px-5 pb-8 text-sm text-mute">
        <p>Your PDF can't be searched after a day, and is then deleted. Its text goes to Pinecone and Groq to be searched and answered, so leave out anything confidential.</p>
        <p className="mt-3">
          Made by <a href="https://abdullahghaffar.vercel.app" target="_blank" rel="noopener" className="plain">Abdullah Ghaffar</a>. <a href="https://github.com/abdullahghaffar9/enterprise-doc-search" target="_blank" rel="noopener" className="plain">See the code</a>
        </p>
      </footer>
    </div>
  );
}
