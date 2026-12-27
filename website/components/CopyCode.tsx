"use client";

import { useEffect, useState } from "react";

/** Makes the Copy button of every code block on the page work. */
export function CopyCode() {
  const [said, setSaid] = useState("");
  useEffect(() => {
    const copy = async (event: MouseEvent) => {
      const button = (event.target as Element).closest<HTMLButtonElement>("button[data-copy]");
      const code = button?.parentElement?.querySelector("code");
      if (!button || !code) return;
      try {
        await navigator.clipboard.writeText(code.textContent ?? "");
      } catch {
        // No clipboard permission: select the code rather than claim success.
        getSelection()?.selectAllChildren(code);
        setSaid("Press copy to copy the selected code");
        return;
      }
      button.textContent = "Copied";
      setSaid("Code copied");
      setTimeout(() => {
        button.textContent = "Copy";
        setSaid("");
      }, 2000);
    };
    document.addEventListener("click", copy);
    return () => document.removeEventListener("click", copy);
  }, []);
  return (
    <span className="sr" aria-live="polite">{said}</span>
  );
}
