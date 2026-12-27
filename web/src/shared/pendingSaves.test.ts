import { expect, test } from "vitest";

import { keepUntilSaved, savesDone } from "./pendingSaves";

test("waiting lasts until every save has been answered", async () => {
  const answered: (() => void)[] = [];
  keepUntilSaved(new Promise((resolve) => answered.push(resolve)));
  let done = false;
  const waiting = savesDone().then(() => (done = true));

  await Promise.resolve();
  expect(done).toBe(false);

  answered.forEach((answer) => {
    answer();
  });
  await waiting;
  expect(done).toBe(true);
});
