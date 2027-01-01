/**
 * The Import tab (#library/import). After
 * docs/design/screens/library/import.html.
 */
import { useOnline } from "../../../shared/useOnline";
import { Waiting } from "../Waiting";
import { ChooseFile } from "./ChooseFile";
import { NothingImported } from "./NothingImported";
import { Progress } from "./Progress";
import { Report, Stopped } from "./Report";
import { useImport } from "./useImport";

type Page = ReturnType<typeof useImport>;

/** The last import, unless there is none or another file is being chosen. */
function reportToShow(page: Page) {
  if (page.state.kind !== "ready") {
    return null;
  }
  const { report } = page.state.value;
  // One that is running is shown whatever else is going on.
  return report?.state !== "running" && page.again ? null : report;
}

function Last({ page }: { page: Page }) {
  const report = reportToShow(page);
  if (!report) {
    return <Choosing page={page} />;
  }
  if (report.state === "running") {
    const count = { done: report.done ?? 0, total: report.total };
    return <Progress fileName={report.file_name} count={count} />;
  }
  if (report.state === "failed") {
    return <Stopped fileName={report.file_name} onTryAgain={page.tryAgain} />;
  }
  return <Report report={report} onAnother={page.chooseAnother} />;
}

function Choosing({ page }: { page: Page }) {
  const online = useOnline();
  return (
    <ChooseFile
      {...page.choice}
      online={online}
      onPick={page.pick}
      onAllow={page.allow}
      onStart={page.start}
    />
  );
}

export function ImportTab() {
  const page = useImport();
  const online = useOnline();

  if (page.sending) {
    return <Progress fileName={page.sending.name} count={null} />;
  }
  if (page.unread) {
    return (
      <NothingImported unread={page.unread} onAnother={page.chooseAnother} />
    );
  }
  // Offline, the choosing step says so itself.
  if (page.state.kind !== "ready" && online) {
    return (
      <Waiting
        state={page.state.kind}
        what="your last import"
        onRetry={page.retry}
      />
    );
  }
  return <Last page={page} />;
}
