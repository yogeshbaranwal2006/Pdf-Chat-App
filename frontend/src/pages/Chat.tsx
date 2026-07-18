import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Paperclip } from "lucide-react";

import { ChatWindow } from "@/components/ChatWindow";
import { PdfList } from "@/components/PdfList";
import { Sidebar } from "@/components/Sidebar";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useChatDetail, useUpdateChat } from "@/hooks/useChats";

export default function Chat() {
  const { chatId } = useParams<{ chatId: string }>();
  const { data: chat } = useChatDetail(chatId);
  const updateChat = useUpdateChat();
  const [isAttachOpen, setIsAttachOpen] = useState(false);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);

  useEffect(() => {
    setSelectedIds(chat?.pdf_ids ?? []);
  }, [chat?.pdf_ids]);

  if (!chatId) return null;

  const handleSaveAttachments = async () => {
    await updateChat.mutateAsync({ id: chatId, pdf_ids: selectedIds });
    setIsAttachOpen(false);
  };

  return (
    <div className="flex h-screen">
      <Sidebar />
      <div className="flex flex-1 flex-col">
        <div className="flex items-center justify-between border-b p-4">
          <h2 className="truncate font-semibold">{chat?.title || "Chat"}</h2>
          <Button variant="outline" size="sm" onClick={() => setIsAttachOpen(true)}>
            <Paperclip className="mr-2 h-4 w-4" />
            {chat?.pdf_ids.length ? `${chat.pdf_ids.length} PDF(s) attached` : "Attach PDFs"}
          </Button>
        </div>
        <div className="flex-1 overflow-hidden">
          <ChatWindow chatId={chatId} />
        </div>
      </div>

      <Dialog open={isAttachOpen} onOpenChange={setIsAttachOpen}>
        <DialogContent className="max-h-[80vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Attach PDFs to this chat</DialogTitle>
          </DialogHeader>
          <PdfList selectable selectedIds={selectedIds} onSelectionChange={setSelectedIds} />
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsAttachOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleSaveAttachments} disabled={updateChat.isPending}>
              Save
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
