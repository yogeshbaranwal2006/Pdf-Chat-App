import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { LayoutDashboard, LogOut, MessageSquarePlus, Search, Trash2, User as UserIcon } from "lucide-react";

import { ThemeToggle } from "@/components/ThemeToggle";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/context/AuthContext";
import { useChats, useCreateChat, useDeleteChat } from "@/hooks/useChats";
import { cn } from "@/lib/utils";

export function Sidebar() {
  const [search, setSearch] = useState("");
  const { data: chats } = useChats(search);
  const createChat = useCreateChat();
  const deleteChat = useDeleteChat();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { chatId } = useParams();

  const handleNewChat = async () => {
    const chat = await createChat.mutateAsync({ pdf_ids: [] });
    navigate(`/chat/${chat.id}`);
  };

  return (
    <div className="flex h-full w-72 flex-col border-r bg-card">
      <div className="flex items-center justify-between p-3">
        <Link to="/dashboard" className="flex items-center gap-2 font-semibold">
          <LayoutDashboard className="h-5 w-5 text-primary" />
          PDF Chat
        </Link>
        <ThemeToggle />
      </div>

      <div className="px-3 pb-2">
        <Button className="w-full" size="sm" onClick={handleNewChat} disabled={createChat.isPending}>
          <MessageSquarePlus className="mr-2 h-4 w-4" /> New Chat
        </Button>
      </div>

      <div className="px-3 pb-2">
        <div className="relative">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search chats…"
            className="pl-8"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      <div className="flex-1 space-y-1 overflow-y-auto px-3">
        {chats?.length === 0 && <p className="p-2 text-xs text-muted-foreground">No chats found.</p>}
        {chats?.map((chat) => (
          <div
            key={chat.id}
            className={cn(
              "group flex items-center justify-between rounded-md px-2 py-2 text-sm hover:bg-accent",
              chatId === chat.id && "bg-accent"
            )}
          >
            <Link to={`/chat/${chat.id}`} className="min-w-0 flex-1 truncate">
              {chat.title}
            </Link>
            <button
              onClick={() => deleteChat.mutate(chat.id)}
              className="ml-2 hidden text-muted-foreground hover:text-destructive group-hover:block"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          </div>
        ))}
      </div>

      <div className="border-t p-3">
        <Link to="/profile" className="mb-2 flex items-center gap-2 rounded-md px-2 py-2 text-sm hover:bg-accent">
          <UserIcon className="h-4 w-4" />
          <span className="truncate">{user?.full_name}</span>
        </Link>
        <Button variant="ghost" size="sm" className="w-full justify-start" onClick={logout}>
          <LogOut className="mr-2 h-4 w-4" /> Log out
        </Button>
      </div>
    </div>
  );
}
