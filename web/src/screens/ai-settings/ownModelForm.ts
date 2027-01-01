/** What the "Your own model" form holds, and what it sends. */
import type { LocalStatus, MessageType, ServerChoice } from "../../api/client";

export const LEVELS = ["off", "low", "medium", "high"];
export const OTHER = "other";

export interface OwnModel {
  address: string;
  messageType: MessageType;
  model: string;
  /** One of LEVELS, or OTHER. */
  thinking: string;
  otherWord: string;
  /** Empty keeps the key already saved for this address. */
  key: string;
  confirmed: boolean;
}

export function formOf(local: LocalStatus): OwnModel {
  const known = LEVELS.includes(local.thinking);
  return {
    address: local.address,
    messageType: local.message_type,
    model: local.model,
    thinking: known ? local.thinking : OTHER,
    otherWord: known ? "" : local.thinking,
    key: "",
    confirmed: local.confirmed,
  };
}

export function choiceOf(form: OwnModel): ServerChoice {
  return {
    address: form.address,
    message_type: form.messageType,
    model: form.model,
    thinking: form.thinking === OTHER ? form.otherWord : form.thinking,
    key: form.key || null,
    confirmed: form.confirmed,
  };
}

/** Whether anything under "Advanced" differs from a new form. */
export function isUnusual(local: LocalStatus): boolean {
  return (
    local.thinking !== "off" ||
    local.message_type !== "openai" ||
    local.key_last_four !== ""
  );
}

/** The tick was for one model at one address, so a new one needs a new tick. */
export function changed(form: OwnModel, part: Partial<OwnModel>): OwnModel {
  const moved = "address" in part || "model" in part;
  return { ...form, ...part, ...(moved && { confirmed: false }) };
}

/** Sonder can check Ollama itself, and an outside address is never private. */
export function needsTick(local: LocalStatus, form: OwnModel): boolean {
  const same = form.address === local.address;
  return !(same && (local.is_ollama === true || local.state === "outside"));
}
