import { ComingLater } from "./ComingLater";
import { FEATURES, YOUR_COPY, type Item } from "../content";
import { SECTION_GAP, SECTION_TITLE, TITLE, WRAP } from "../layout";

function Rows({ items }: { items: readonly Item[] }) {
  return (
    <ul className="mt-9">
      {items.map(({ title, text, later }) => (
        <li
          key={title}
          className="grid grid-cols-[minmax(0,2fr)_minmax(0,3fr)] items-baseline gap-x-10 gap-y-2 border-t border-line py-6.5 max-sm:grid-cols-[minmax(0,1fr)]"
        >
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <h3 className={`${TITLE} text-[clamp(28px,3.2vw,40px)]`}>
              {title}
            </h3>
            {later && <ComingLater />}
          </div>
          <p className="max-w-[560px] text-lg text-quiet">{text}</p>
        </li>
      ))}
    </ul>
  );
}

export function Features() {
  return (
    <section id="features" className={`${WRAP} ${SECTION_GAP}`}>
      <h2 className={SECTION_TITLE}>One home for how you think.</h2>
      <Rows items={FEATURES} />
    </section>
  );
}

export function YourCopy() {
  return (
    <section
      id="yours"
      className={`${SECTION_GAP} mt-[clamp(80px,10vw,130px)] bg-panel pb-[clamp(60px,8vw,100px)]`}
    >
      <div className={WRAP}>
        <h2 className={SECTION_TITLE}>Your copy, on your computer.</h2>
        <Rows items={YOUR_COPY} />
      </div>
    </section>
  );
}
