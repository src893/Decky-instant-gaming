import { definePlugin } from "@decky/api";
import { staticClasses } from "@decky/ui";
import { IgIcon } from "./components/IgIcon";
import { QamPanel } from "./components/QamPanel";

export default definePlugin(() => ({
  name: "Decky-instant-gaming",
  titleView: <div className={staticClasses.Title}>Decky-instant-gaming</div>,
  content: <QamPanel />,
  icon: <IgIcon />,
  onDismount() {},
}));
