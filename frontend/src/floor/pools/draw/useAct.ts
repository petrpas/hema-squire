import { useState } from "react";
import { useTranslation } from "react-i18next";

import { refusalText } from "../refusal";

/** Run an action on the draw, keep why it was refused, and read the draw
 *  again either way. */
export function useAct(onChanged: () => void): {
  refusal: string | null;
  clear: () => void;
  act: (action: () => Promise<unknown>) => Promise<void>;
} {
  const { t } = useTranslation();
  const [refusal, setRefusal] = useState<string | null>(null);

  async function act(action: () => Promise<unknown>) {
    setRefusal(null);
    try {
      await action();
    } catch (error) {
      setRefusal(refusalText(t, error));
    }
    onChanged();
  }

  return { refusal, clear: () => setRefusal(null), act };
}
