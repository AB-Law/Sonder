/** "Ask about": real life, or one space that is kept separate. */
import type { Space } from "../../shared/spaceApi";
import { stop } from "./asking";
import { chooseWorld, REAL_LIFE, type World } from "./conversation";

interface Props {
  spaces: readonly Space[];
  world: World;
}

export function WorldPicker({ spaces, world }: Props) {
  const separate = spaces.filter((space) => space.kept_separate);

  return (
    <label className="assistant-pick">
      Ask about
      <select
        value={world.id ?? ""}
        onChange={(event) => {
          const space = separate.find(({ id }) => id === event.target.value);
          // An answer still on its way belongs to the old world.
          stop();
          chooseWorld(space ? { id: space.id, name: space.name } : REAL_LIFE);
        }}
      >
        <option value="">{REAL_LIFE.name}</option>
        {separate.map((space) => (
          <option key={space.id} value={space.id}>
            {space.name} (separate)
          </option>
        ))}
      </select>
    </label>
  );
}
