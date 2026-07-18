import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { api } from "@/lib/axios";
import type { Chat, ChatDetail } from "@/lib/types";

export function useChats(search?: string) {
  return useQuery({
    queryKey: ["chats", search ?? ""],
    queryFn: async () => {
      const { data } = await api.get<Chat[]>("/chats", { params: search ? { search } : {} });
      return data;
    },
  });
}

export function useChatDetail(chatId: string | undefined) {
  return useQuery({
    queryKey: ["chats", chatId],
    queryFn: async () => {
      const { data } = await api.get<ChatDetail>(`/chats/${chatId}`);
      return data;
    },
    enabled: !!chatId,
  });
}

export function useCreateChat() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: { title?: string; pdf_ids: string[] }) => {
      const { data } = await api.post<Chat>("/chats", payload);
      return data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["chats"] });
    },
    onError: () => toast.error("Failed to create chat"),
  });
}

export function useUpdateChat() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, ...payload }: { id: string; title?: string; pdf_ids?: string[] }) => {
      const { data } = await api.patch<Chat>(`/chats/${id}`, payload);
      return data;
    },
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ["chats"] });
      queryClient.invalidateQueries({ queryKey: ["chats", variables.id] });
    },
    onError: () => toast.error("Failed to update chat"),
  });
}

export function useDeleteChat() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/chats/${id}`);
    },
    onSuccess: () => {
      toast.success("Chat deleted");
      queryClient.invalidateQueries({ queryKey: ["chats"] });
    },
    onError: () => toast.error("Failed to delete chat"),
  });
}
