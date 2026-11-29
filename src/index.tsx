import { definePlugin } from "@decky/api";
import { IgIcon } from "./components/IgIcon";
import { QamPanel } from "./components/QamPanel";

export default definePlugin(() => ({
  name: "Decky-instant-gaming",
  titleView: <div>Decky-instant-gaming</div>,
  content: <QamPanel />,
  icon: <IgIcon />,
  onDismount() {},
}));
