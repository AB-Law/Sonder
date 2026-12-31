import { useEffect, useRef } from "react";

import { allSpaces } from "../../shared/spaceApi";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { useLoad } from "../../shared/useLoad";
import { choices, chosen, whoAnswers } from "./answerers";
import { AskForm } from "./AskForm";
import { Banners } from "./Banners";
import { change, conversation, useConversation } from "./conversation";
import { Start } from "./Start";
import { Talk } from "./Talk";
import { WorldPicker } from "./WorldPicker";
import "./assistant.css";

const BOX_ID = "assistant-question";

/** After "Back to the answer", the keyboard returns to the quote it opened. */
function useReturnToQuote() {
  useEffect(() => {
    const { opened } = conversation();
    if (opened) {
      document.getElementById(opened.linkId)?.focus();
    }
  }, []);
}

export function AssistantScreen() {
  useDocumentTitle("Assistant · Sonder");
  const held = useConversation();
  const models = useLoad(whoAnswers);
  const spaces = useLoad(allSpaces);
  const box = useRef<HTMLTextAreaElement>(null);
  useReturnToQuote();

  const all = models.state.kind === "ready" ? choices(models.state.value) : [];
  const choice = chosen(all, held.place);
  // A refusal may mean the choices have changed, so they are read again.
  const reload = models.retry;
  return (
    <main className="assistant arrive">
      <header className="assistant-head">
        <h1>Assistant</h1>
        <WorldPicker
          spaces={spaces.state.kind === "ready" ? spaces.state.value : []}
          world={held.world}
        />
      </header>
      <Banners models={models.state} choices={all} onRetry={reload} />
      <div className="assistant-talk">
        {held.switched && (
          <p className="assistant-notice" role="status">
            Now asking about {held.world.name} only. This is a new conversation:
            the last one was cleared and is not sent along.
          </p>
        )}
        {held.turns.length === 0 && !held.switched && (
          <Start
            onIdea={(idea) => {
              change({ draft: idea });
              box.current?.focus();
            }}
          />
        )}
        <Talk turns={held.turns} choices={all} onRefused={reload} />
      </div>
      <AskForm
        boxId={BOX_ID}
        box={box}
        choices={all}
        choice={choice}
        draft={held.draft}
        working={held.turns.some((turn) => turn.outcome.kind === "working")}
      />
    </main>
  );
}
