import type { Answer, Source } from '../lib/api';

interface Props { question: string; answer: Answer; link: (filename: string, page: number) => string | undefined; many: boolean }

const SAYS = {
  not_found: "I couldn't find that in the document.",
  unavailable: "The free limit for written answers is used up for now. These are the passages closest to your question.",
};

export default function Result({ question, answer, link, many }: Props) {
  /** Opens the PDF at the page. After a reload the browser no longer has the file, so it goes to the passage instead. */
  const Page = ({ source, index, marked }: { source: Source; index: number; marked?: boolean }) => {
    const href = link(source.filename, source.page);
    return (
      <a href={href ?? `#passage-${index}`} {...(href && { target: '_blank', rel: 'noopener' })} className={`page ${marked ? 'marked hover:underline' : 'plain -ml-2'}`}>
        Page {source.page}
      </a>
    );
  };
  const numbered = answer.sources.map((source, index) => ({ source, index }));
  const cited = numbered.filter(({ source }) => source.cited);
  const pages = cited.filter(({ source }, i) => cited.findIndex((c) => c.source.page === source.page && c.source.filename === source.filename) === i);

  return (
    <article className="rounded-md bg-sheet p-6 shadow-sm sm:p-10">
      <h2 className="text-mute">{question}</h2>
      <p className="mt-3 text-pretty font-page text-2xl leading-snug sm:text-[1.7rem]">{answer.status === 'answered' ? answer.answer : SAYS[answer.status]}</p>
      {pages.length > 0 && (
        <p className="mt-5 flex flex-wrap items-center gap-3">
          {pages.map(({ source, index }) => <Page key={index} source={source} index={index} marked />)}
        </p>
      )}

      {numbered.length > 0 && (
        <details open={answer.status === 'unavailable'} key={question} className="mt-8 border-t border-line pt-5">
          <summary className="cursor-pointer font-bold">{answer.status === 'not_found' ? 'The closest passages' : 'Read the passages'}</summary>
          <ol className="mt-5 space-y-6">
            {[...cited, ...numbered.filter(({ source }) => !source.cited)].map(({ source, index }) => (
              <li key={index} id={`passage-${index}`} className="scroll-mt-6">
                <div className="flex flex-wrap items-baseline gap-x-4">
                  <Page source={source} index={index} />
                  {many && <span className="text-sm text-mute">{source.filename}</span>}
                </div>
                <p className="mt-1 font-page leading-relaxed">
                  {source.cited ? <mark className="marked box-decoration-clone px-0.5">{source.text}</mark> : source.text}
                </p>
              </li>
            ))}
          </ol>
        </details>
      )}
    </article>
  );
}
