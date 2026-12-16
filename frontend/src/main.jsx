import { render } from "preact";

import { EncoderProvider } from "./encoder_context.jsx";
import { Log } from "./log.jsx";
import { Modal } from "./modal.jsx";
import { Video } from "./video.jsx";
import { Monitoramento } from "./monitoramento.jsx";
import { Controls } from "./controls.jsx";

function App() {
  return <>
    <EncoderProvider>
      <Video />
      <Monitoramento />
      <Log />
      <Controls />
      <Modal />
    </EncoderProvider>
  </>;
}

render(<App />, document.getElementById("app"))
