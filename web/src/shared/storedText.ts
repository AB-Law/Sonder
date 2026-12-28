/** What the history screen asks of whoever can show a stored document. */
import type { ComponentType } from "react";

import type { Version } from "../api/client";

export type StoredContent = Version["content"];

/** Shows one document, read only. It reads it once, when first shown. */
export type StoredText = ComponentType<{ content: StoredContent }>;
