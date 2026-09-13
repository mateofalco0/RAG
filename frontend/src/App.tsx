import { ChatWindow } from "./components/ChatWindow";
import { DocumentManager } from "./components/DocumentManager";

function App() {
  return (
    <div className="app-layout">
      <aside className="sidebar">
        <DocumentManager />
      </aside>
      <main className="main">
        <h1>RAG Chat</h1>
        <ChatWindow />
      </main>
    </div>
  );
}

export default App;
