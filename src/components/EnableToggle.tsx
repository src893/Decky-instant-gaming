import { PanelSectionRow, ToggleField } from "@decky/ui";

interface Props {
  label: string;
  description: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function EnableToggle(props: Props) {
  return (
    <PanelSectionRow>
      <ToggleField
        label={props.label}
        description={props.description}
        checked={props.checked}
        onChange={props.onChange}
      />
    </PanelSectionRow>
  );
}
