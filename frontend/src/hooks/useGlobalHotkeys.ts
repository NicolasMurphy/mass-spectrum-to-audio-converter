import { useEffect } from "react";

export function useGlobalHotkeys() {
  useEffect(() => {
    const handleGlobalKeyDown = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey || e.isComposing) return;
      if (document.querySelector("dialog[open]")) return;

      const activeElement = document.activeElement;

      if (e.key === "Enter") {
        const onPageOrForm =
          !activeElement ||
          activeElement === document.body ||
          activeElement.closest("form");
        if (!onPageOrForm || activeElement?.matches("button, textarea")) {
          return;
        }
        const submitButton = document.querySelector('button[type="submit"]');
        if (submitButton) {
          (submitButton as HTMLButtonElement).click();
        }
        return;
      }

      if (e.key === "r") {
        if (
          activeElement?.tagName === "INPUT" ||
          activeElement?.tagName === "TEXTAREA"
        ) {
          return;
        }
        const randomButton = document.querySelector(
          '[data-random-button="true"]'
        ) as HTMLButtonElement | null;
        if (randomButton) {
          randomButton.click();
          if (document.activeElement === randomButton) {
            randomButton.blur();
          }
        }
      }
    };

    document.addEventListener("keydown", handleGlobalKeyDown);

    return () => {
      document.removeEventListener("keydown", handleGlobalKeyDown);
    };
  }, []);
}
