import React from "react";
import ChatHistory from "../chat/ChatHistory.jsx";

/** Layout-level sidebar; chat history and its actions are implemented in ChatHistory. */
export default function Sidebar(props) {
  return <ChatHistory {...props} />;
}
