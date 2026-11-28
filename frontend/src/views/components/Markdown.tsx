import type { ReactNode } from "react";

/** Tiny safe Markdown subset used by reports and chat: **bold**, _italic_, "- " bullets, [kb:id] citations. No raw HTML. */
function inline(text: string): ReactNode[] {
  const out: ReactNode[] = []; const re = /\*\*(.+?)\*\*|(?<![\w])_(.+?)_(?![\w])|\*(.+?)\*|\[kb:([^\]]+)\]/g;
  let last = 0, m: RegExpExecArray | null, k = 0;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    if (m[1]) out.push(<strong key={k++}>{m[1]}</strong>);
    else if (m[2] || m[3]) out.push(<em key={k++}>{m[2] ?? m[3]}</em>);
    else out.push(<span key={k++} className="cite">kb:{m[4]}</span>);
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

export default function Markdown({ text }: { text: string }) {
  const blocks: ReactNode[] = []; let list: string[] = [];
  const flush = () => { if (list.length) { blocks.push(<ul key={blocks.length}>{list.map((l, i) => <li key={i}>{inline(l)}</li>)}</ul>); list = []; } };
  for (const line of text.split("\n")) {
    if (/^\s*[-*] /.test(line)) { list.push(line.replace(/^\s*[-*] /, "")); continue; }
    flush();
    if (line.trim()) blocks.push(<p key={blocks.length}>{inline(line)}</p>);
  }
  flush();
  return <div className="md">{blocks}</div>;
}
