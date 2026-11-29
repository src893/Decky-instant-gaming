import { toaster } from "@decky/api";
import { ButtonItem, PanelSectionRow } from "@decky/ui";

interface Props {
  label: string;
  success: string | ((result: unknown) => string);
  failure: string;
  run: () => Promise<unknown>;
}

async function notify(props: Props): Promise<void> {
  try {
    const result = await props.run();
    const { success } = props;
    const body = typeof success === "function" ? success(result) : success;
    toaster.toast({ title: "Decky-instant-gaming", body });
  } catch {
    toaster.toast({ title: "Decky-instant-gaming", body: props.failure });
  }
}

export function ActionButton(props: Props) {
  return (
    <PanelSectionRow>
      <ButtonItem layout="below" onClick={() => void notify(props)}>
        {props.label}
      </ButtonItem>
    </PanelSectionRow>
  );
}
