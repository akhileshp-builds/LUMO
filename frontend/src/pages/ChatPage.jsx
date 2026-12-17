import { useParams } from "react-router-dom";
import { ChatWindow } from "../features/chat/components/ChatWindow";
import { WelcomeScreen } from "../features/chat/components/WelcomeScreen";

export function ChatPage() {
  const { conversationId } = useParams();
  return conversationId ? <ChatWindow /> : <WelcomeScreen />;
}
