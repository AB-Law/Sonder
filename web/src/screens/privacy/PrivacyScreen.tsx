/**
 * The privacy page, at #privacy. It opens without signing in. Its wording is in
 * content.ts.
 */
import { useEffect, useState } from "react";

import { privacyPrivacyContact } from "../../api/client";
import { FRONT_PAGE_ADDRESS } from "../../session/address";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { CHANGES, SECTIONS, type Line, type Section } from "./content";

/** The address to write to, or "" while unknown or when none is set. */
function useContact(): string {
  const [contact, setContact] = useState("");
  useEffect(() => {
    void privacyPrivacyContact().then(({ data }) => {
      setContact(data?.contact ?? "");
    });
  }, []);
  return contact;
}

function Item({ lead, text }: Line) {
  return (
    <li>
      {lead !== undefined && <strong>{lead} </strong>}
      {text}
    </li>
  );
}

function Part({ title, before = [], list = [], after = [] }: Section) {
  return (
    <section className="grid gap-3">
      <h2 className="mt-4 font-display text-3xl">{title}</h2>
      {before.map((text) => (
        <p key={text}>{text}</p>
      ))}
      {list.length > 0 && (
        <ul className="grid list-disc gap-2 pl-5">
          {list.map((line) => (
            <Item key={line.text} {...line} />
          ))}
        </ul>
      )}
      {after.map((text) => (
        <p key={text}>{text}</p>
      ))}
    </section>
  );
}

export function PrivacyScreen() {
  useDocumentTitle("Privacy on this Sonder");
  const contact = useContact();
  // The page before may have been scrolled far down.
  useEffect(() => {
    document.documentElement.scrollTop = 0;
  }, []);

  return (
    <main className="mx-auto grid max-w-[68ch] gap-4 px-5 py-8 leading-relaxed">
      <a
        href={FRONT_PAGE_ADDRESS}
        className="flex min-h-11 items-center justify-self-start font-display text-3xl text-accent"
      >
        Sonder
      </a>
      <h1 className="font-display text-5xl leading-tight">
        Privacy on this Sonder
      </h1>
      <p>
        Read this before you sign up.{" "}
        <strong>Whoever runs this server can read what you store here</strong>,
        including your journal. Your writing is not encrypted in a way that
        hides it from them. If that is not acceptable, do not put it here. You
        can run your own copy of Sonder on your own computer instead.
      </p>
      {SECTIONS.map((section) => (
        <Part key={section.title} {...section} />
      ))}
      <section className="grid gap-3">
        <h2 className="mt-4 font-display text-3xl">Changes and contact</h2>
        <p>{CHANGES}</p>
        <p>
          {contact === ""
            ? "Questions: ask the person who invited you."
            : `Questions: ${contact}`}
        </p>
      </section>
    </main>
  );
}
