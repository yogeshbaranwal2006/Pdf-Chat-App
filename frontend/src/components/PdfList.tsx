import { useState } from "react";
import { CheckCircle2, FileText, Loader2, MoreVertical, Pencil, Trash2, XCircle } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { useDeletePdf, usePdfs, useRenamePdf } from "@/hooks/usePdfs";
import type { PDFDocument } from "@/lib/types";
import { cn } from "@/lib/utils";

const statusIcon = {
  processing: <Loader2 className="h-3.5 w-3.5 animate-spin text-amber-500" />,
  ready: <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />,
  failed: <XCircle className="h-3.5 w-3.5 text-destructive" />,
};

interface PdfListProps {
  selectable?: boolean;
  selectedIds?: string[];
  onSelectionChange?: (ids: string[]) => void;
}

export function PdfList({ selectable = false, selectedIds = [], onSelectionChange }: PdfListProps) {
  const { data: pdfs, isLoading } = usePdfs();
  const deleteMutation = useDeletePdf();
  const renameMutation = useRenamePdf();
  const [renameTarget, setRenameTarget] = useState<PDFDocument | null>(null);
  const [newName, setNewName] = useState("");

  const toggleSelection = (id: string) => {
    if (!onSelectionChange) return;
    onSelectionChange(selectedIds.includes(id) ? selectedIds.filter((i) => i !== id) : [...selectedIds, id]);
  };

  if (isLoading) {
    return <p className="text-sm text-muted-foreground">Loading your PDFs…</p>;
  }

  if (!pdfs || pdfs.length === 0) {
    return <p className="text-sm text-muted-foreground">No PDFs uploaded yet.</p>;
  }

  return (
    <>
      <div className="flex flex-col gap-2">
        {pdfs.map((pdf) => (
          <div
            key={pdf.id}
            onClick={() => selectable && toggleSelection(pdf.id)}
            className={cn(
              "flex items-center justify-between gap-3 rounded-md border p-3 transition-colors",
              selectable && "cursor-pointer hover:bg-accent",
              selectable && selectedIds.includes(pdf.id) && "border-primary bg-primary/5"
            )}
          >
            <div className="flex min-w-0 items-center gap-3">
              <FileText className="h-4 w-4 shrink-0 text-muted-foreground" />
              <div className="min-w-0">
                <p className="truncate text-sm font-medium">{pdf.display_name}</p>
                <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                  {statusIcon[pdf.status]}
                  <span className="capitalize">{pdf.status}</span>
                  {pdf.page_count > 0 && <span>· {pdf.page_count} pages</span>}
                </div>
              </div>
            </div>

            {!selectable && (
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="ghost" size="icon" onClick={(e) => e.stopPropagation()}>
                    <MoreVertical className="h-4 w-4" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem
                    onClick={() => {
                      setRenameTarget(pdf);
                      setNewName(pdf.display_name);
                    }}
                  >
                    <Pencil className="mr-2 h-4 w-4" /> Rename
                  </DropdownMenuItem>
                  <DropdownMenuItem
                    className="text-destructive"
                    onClick={() => deleteMutation.mutate(pdf.id)}
                  >
                    <Trash2 className="mr-2 h-4 w-4" /> Delete
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            )}
          </div>
        ))}
      </div>

      <Dialog open={!!renameTarget} onOpenChange={(open) => !open && setRenameTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Rename PDF</DialogTitle>
          </DialogHeader>
          <Input value={newName} onChange={(e) => setNewName(e.target.value)} />
          <DialogFooter>
            <Button variant="outline" onClick={() => setRenameTarget(null)}>
              Cancel
            </Button>
            <Button
              onClick={() => {
                if (renameTarget && newName.trim()) {
                  renameMutation.mutate({ id: renameTarget.id, displayName: newName.trim() });
                  setRenameTarget(null);
                }
              }}
            >
              Save
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
