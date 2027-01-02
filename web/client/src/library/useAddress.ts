import { useEffect, useState } from "react";
import { readAddress } from "./address";

/** The address as the browser last changed it: a link, Back, or a run picked. */
export function useAddress() {
  const [address, setAddress] = useState(() => readAddress(location.hash));
  useEffect(() => {
    const follow = () => setAddress(readAddress(location.hash));
    addEventListener("hashchange", follow);
    return () => removeEventListener("hashchange", follow);
  }, []);
  return address;
}
