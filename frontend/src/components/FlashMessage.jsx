import { useAuth } from "../auth/AuthContext";
import Alert from "./Alert";

export default function FlashMessage() {
  const { flash } = useAuth();
  return flash ? <Alert type={flash.type}>{flash.text}</Alert> : null;
}
