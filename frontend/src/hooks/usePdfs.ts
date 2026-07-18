import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { api } from "@/lib/axios";
import type { PDFDocument } from "@/lib/types";

export function usePdfs() {
  return useQuery({
    queryKey: ["pdfs"],
    queryFn: async () => {
      const { data } = await api.get<PDFDocument[]>("/pdfs");
      return data;
    },
    refetchInterval: (query) => {
      const hasProcessing = query.state.data?.some((p) => p.status === "processing");
      return hasProcessing ? 3000 : false;
    },
  });
}

export function useUploadPdf() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      const { data } = await api.post("/pdfs", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return data;
    },
    onSuccess: () => {
      toast.success("PDF uploaded and is being processed");
      queryClient.invalidateQueries({ queryKey: ["pdfs"] });
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.detail || "Failed to upload PDF");
    },
  });
}

export function useRenamePdf() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, displayName }: { id: string; displayName: string }) => {
      const { data } = await api.patch(`/pdfs/${id}`, { display_name: displayName });
      return data;
    },
    onSuccess: () => {
      toast.success("PDF renamed");
      queryClient.invalidateQueries({ queryKey: ["pdfs"] });
    },
    onError: () => toast.error("Failed to rename PDF"),
  });
}

export function useDeletePdf() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/pdfs/${id}`);
    },
    onSuccess: () => {
      toast.success("PDF deleted");
      queryClient.invalidateQueries({ queryKey: ["pdfs"] });
    },
    onError: () => toast.error("Failed to delete PDF"),
  });
}
