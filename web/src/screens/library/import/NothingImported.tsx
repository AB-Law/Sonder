/** A PDF that could not be used, such as a scanned one. */
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { Heading } from "./Heading";

export interface Unread {
  name: string;
  why: string;
}

export function NothingImported({
  unread,
  onAnother,
}: Readonly<{ unread: Unread; onAnother: () => void }>) {
  return (
    <div role="alert" className="grid justify-items-start gap-3">
      <Heading>Nothing was imported</Heading>
      <p className="wrap-anywhere text-quiet">{unread.name}</p>
      <p>{unread.why}</p>
      <PrimaryButton onClick={onAnother}>Choose another file</PrimaryButton>
    </div>
  );
}
