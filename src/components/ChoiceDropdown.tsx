import { DropdownItem, PanelSectionRow } from "@decky/ui";

interface Props<T extends string | number> {
  label: string;
  value: T;
  choices: readonly T[];
  describe: (choice: T) => string;
  onChange: (choice: T) => void;
}

export function ChoiceDropdown<T extends string | number>(props: Props<T>) {
  const options = props.choices.map((data) => ({
    data,
    label: props.describe(data),
  }));
  return (
    <PanelSectionRow>
      <DropdownItem
        label={props.label}
        rgOptions={options}
        selectedOption={props.value}
        onChange={(option) => props.onChange(option.data as T)}
      />
    </PanelSectionRow>
  );
}
