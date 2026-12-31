/** Before the first question: what this is, and two to try. */
const IDEAS = [
  "What have I written about ambition?",
  "What did I decide about the canal walk?",
];

export function Start({ onIdea }: { onIdea: (idea: string) => void }) {
  return (
    <div className="assistant-start">
      <h2>Ask what you have written</h2>
      <p>
        Every point quotes your own words. The assistant reads and never changes
        a note. Nothing here is saved: closing the page clears it.
      </p>
      <ul>
        {IDEAS.map((idea) => (
          <li key={idea}>
            <button
              type="button"
              onClick={() => {
                onIdea(idea);
              }}
            >
              {idea}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
