import { useNavigate } from "react-router-dom";
import { MessageSquare } from "lucide-react";

import { PdfList } from "@/components/PdfList";
import { PdfUploader } from "@/components/PdfUploader";
import { Sidebar } from "@/components/Sidebar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useChats } from "@/hooks/useChats";

export default function Dashboard() {
  const { data: chats } = useChats();
  const navigate = useNavigate();

  return (
    <div className="flex h-screen">
      <Sidebar />
      <div className="flex-1 overflow-y-auto p-6">
        <h1 className="mb-6 text-2xl font-bold">Dashboard</h1>

        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Upload PDFs</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <PdfUploader />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Your PDFs</CardTitle>
            </CardHeader>
            <CardContent>
              <PdfList />
            </CardContent>
          </Card>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle className="text-lg">Recent Chats</CardTitle>
          </CardHeader>
          <CardContent>
            {chats && chats.length > 0 ? (
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {chats.slice(0, 6).map((chat) => (
                  <button
                    key={chat.id}
                    onClick={() => navigate(`/chat/${chat.id}`)}
                    className="flex items-center gap-2 rounded-md border p-3 text-left text-sm hover:bg-accent"
                  >
                    <MessageSquare className="h-4 w-4 shrink-0 text-muted-foreground" />
                    <span className="truncate">{chat.title}</span>
                  </button>
                ))}
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">No chats yet. Start a new chat from the sidebar.</p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
