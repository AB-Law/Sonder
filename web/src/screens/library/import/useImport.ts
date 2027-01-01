/** The steps of an import: choosing a file, sending it, and watching it. */
import { useCallback, useEffect, useState } from "react";

import { useLoad } from "../../../shared/useLoad";
import {
  isPdf,
  MAX_PDF_BYTES,
  MAX_ZIP_BYTES,
  PDF_TOO_BIG,
  readLast,
  RUNNING_ALREADY,
  TOO_BIG,
  upload,
  uploading,
  type ImportReport,
  type Upload,
} from "./importApi";
import type { Unread } from "./NothingImported";

/** How often the count is read while files are being read. */
const AGAIN_MS = 1000;

function whyNot(file: File): string | null {
  if (isPdf(file.name)) {
    return file.size > MAX_PDF_BYTES ? PDF_TOO_BIG : null;
  }
  if (!file.name.toLowerCase().endsWith(".zip")) {
    return "Choose a .zip or a .pdf file.";
  }
  return file.size > MAX_ZIP_BYTES ? TOO_BIG : null;
}

function useReport() {
  const { state, retry, replace } = useLoad(readLast);
  const running =
    state.kind === "ready" && state.value.report?.state === "running";

  const refresh = useCallback(async () => {
    const last = await readLast();
    if (last) {
      replace(last);
    }
  }, [replace]);

  useEffect(() => {
    if (!running) {
      return;
    }
    const timer = window.setInterval(() => void refresh(), AGAIN_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [running, refresh]);

  return { state, retry, replace, refresh };
}

interface Choice {
  file: File | null;
  /** Unticked for every new import, and never stored. */
  cloud: boolean;
  /** Why the last file was not imported. */
  refusal: string | null;
}

const NOTHING: Choice = { file: null, cloud: false, refusal: null };

interface Outcome {
  onReport: (report: ImportReport) => void;
  onRunning: () => Promise<void>;
  onRefused: (words: string) => void;
  onUnread: (unread: Unread) => void;
}

/** The upload under way, if any, and what to do once it is answered. */
function useSending({ onReport, onRunning, onRefused, onUnread }: Outcome) {
  const [sending, setSending] = useState<Upload | null>(uploading);

  useEffect(() => {
    if (!sending) {
      return;
    }
    let wanted = true;
    void sending.reply.then(async (started) => {
      if (!wanted) {
        return;
      }
      if ("report" in started) {
        onReport(started.report);
      } else if ("unread" in started) {
        onUnread({ name: sending.name, why: started.unread });
      } else if (started.refused === RUNNING_ALREADY) {
        await onRunning();
      } else {
        onRefused(`${sending.name} was not imported. ${started.refused}`);
      }
      setSending(null);
    });
    return () => {
      wanted = false;
    };
  }, [sending, onReport, onRunning, onRefused, onUnread]);

  return { sending, setSending };
}

/** The file chosen, the cloud box, and whether another is being chosen. */
function useChoice() {
  const [choice, setChoice] = useState<Choice>(NOTHING);
  // Choosing again, although there is a last report to show.
  const [again, setAgain] = useState(false);

  const pick = useCallback((file: File) => {
    const why = whyNot(file);
    setAgain(true);
    setChoice(({ cloud }) => ({
      cloud,
      file: why ? null : file,
      refusal: why ? `${file.name} was not imported. ${why}` : null,
    }));
  }, []);
  const allow = useCallback((cloud: boolean) => {
    setChoice((now) => ({ ...now, cloud }));
  }, []);
  const refuse = useCallback((refusal: string | null) => {
    setChoice((now) => ({ ...now, cloud: false, refusal }));
  }, []);
  const chooseAnother = useCallback(() => {
    setChoice(NOTHING);
    setAgain(true);
  }, []);

  return { choice, again, setAgain, pick, allow, refuse, chooseAnother };
}

export function useImport() {
  const { state, retry, replace, refresh } = useReport();
  const { setAgain, refuse, ...chosen } = useChoice();

  const onReport = useCallback(
    (report: ImportReport) => {
      replace({ report });
      setAgain(false);
    },
    [replace, setAgain],
  );
  const onRunning = useCallback(async () => {
    await refresh();
    setAgain(false);
  }, [refresh, setAgain]);
  // Why the last PDF could not be used, until another file is chosen.
  const [unread, setUnread] = useState<Unread | null>(null);
  const { sending, setSending } = useSending({
    onReport,
    onRunning,
    onRefused: refuse,
    onUnread: setUnread,
  });

  function chooseAnother() {
    setUnread(null);
    chosen.chooseAnother();
  }

  function start() {
    const { file, cloud } = chosen.choice;
    if (file) {
      refuse(null);
      setSending(upload(file, cloud));
    }
  }

  /** Back to the file that was chosen, if this screen still has it. */
  function tryAgain() {
    setAgain(true);
  }

  return {
    ...chosen,
    chooseAnother,
    unread,
    state,
    retry,
    sending,
    start,
    tryAgain,
  };
}
