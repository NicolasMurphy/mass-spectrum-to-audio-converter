import { useEffect, useState } from "react";

const TEXT_INPUT_TYPES = new Set([
  "text",
  "search",
  "number",
  "email",
  "url",
  "tel",
  "password",
]);

function isTextEntry(el: EventTarget | null): boolean {
  if (!(el instanceof HTMLElement)) return false;
  if (el.isContentEditable || el.tagName === "TEXTAREA") return true;
  return el instanceof HTMLInputElement && TEXT_INPUT_TYPES.has(el.type);
}

export function useTextEntryFocused(): boolean {
  const [focused, setFocused] = useState(() =>
    isTextEntry(document.activeElement)
  );

  useEffect(() => {
    const handleFocusIn = (e: FocusEvent) => setFocused(isTextEntry(e.target));
    const handleFocusOut = (e: FocusEvent) =>
      setFocused(isTextEntry(e.relatedTarget));
    document.addEventListener("focusin", handleFocusIn);
    document.addEventListener("focusout", handleFocusOut);
    setFocused(isTextEntry(document.activeElement));
    return () => {
      document.removeEventListener("focusin", handleFocusIn);
      document.removeEventListener("focusout", handleFocusOut);
    };
  }, []);

  return focused;
}
