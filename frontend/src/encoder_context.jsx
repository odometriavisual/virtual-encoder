import { createContext } from "preact";
import { useEffect, useState, useContext } from "preact/hooks";
import * as encoder_api from "./encoder_api.js";

export const EncoderContext = createContext();

export function useEncoder() {
  return useContext(EncoderContext);
}

export function EncoderProvider({children}) {
  const error_status = {
    version: "",
    rpi5: false, // { temp: 33., ip: '0.0.0.0', },
    display: false,
    camera: false,
    imu: false,
    pos: { x: 0., y: 0., sr: 1., dx: 0., dy: 0. },
    modo: 'Desligado',
    estado: '',
  };

  const [status, set_status] = useState(error_status);
  const [brightness, set_brightness] = useState(1.0);
  const [log, set_log] = useState([]);

  const [points, set_points] = useState([]);

  const [modal, set_modal] = useState(null);

  const encoder_context_value = {
    status, set_status,
    brightness, set_brightness,
    log, set_log,
    points, set_points,
    modal, set_modal,
  };

  useEffect(() => encoder_api.fetch_status_stream(set_status, error_status, set_log), []);

  return (
    <EncoderContext.Provider value={encoder_context_value}>
      {children}
    </EncoderContext.Provider>
  )
}
