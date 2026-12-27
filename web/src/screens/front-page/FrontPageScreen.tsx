import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { accountLinks } from "./accountLinks";
import { Features, YourCopy } from "./sections/Features";
import { Footer } from "./sections/Footer";
import { Hero } from "./sections/Hero";
import { LastCall } from "./sections/LastCall";
import { NoteWeb } from "./note-web/NoteWeb";
import { TopBar } from "./sections/TopBar";

/** What a visitor sees first. */
export function FrontPageScreen({ hasAccount }: { hasAccount: boolean }) {
  useDocumentTitle("Sonder");
  const links = accountLinks(hasAccount);

  return (
    <div className="leading-[1.6]">
      <TopBar link={links.top} />
      <main>
        <Hero link={links.hero} />
        <NoteWeb />
        <Features />
        <YourCopy />
        <LastCall link={links.last} />
      </main>
      <Footer />
    </div>
  );
}
