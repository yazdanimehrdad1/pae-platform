import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { optimizerApi } from '@/api';
import type { SizingProfilePreviewRequest, SizingStudy, SizingStudyWriteRequest } from '@/api/types/optimizer';

export const sizingKeys = {
  studies: ['sizing', 'studies'] as const,
  study: (studyId: number) => ['sizing', 'study', studyId] as const,
  checklist: (studyId: number) => ['sizing', 'study', studyId, 'checklist'] as const,
  preview: (body: SizingProfilePreviewRequest | null) => ['sizing', 'preview', body] as const,
};

export function useSizingStudies() {
  return useQuery({ queryKey: sizingKeys.studies, queryFn: optimizerApi.listStudies });
}

export function useSizingStudy(studyId: number | null) {
  return useQuery({
    queryKey: sizingKeys.study(studyId ?? 0),
    queryFn: () => optimizerApi.getStudy(studyId ?? 0),
    enabled: studyId !== null,
  });
}

export function useSizingChecklist(studyId: number | null) {
  return useQuery({
    queryKey: sizingKeys.checklist(studyId ?? 0),
    queryFn: () => optimizerApi.getChecklist(studyId ?? 0),
    enabled: studyId !== null,
  });
}

/** The data preview of the given inputs (null: nothing to preview yet). The same inputs are
 * read once: the historian isn't asked again until they change. */
export function useProfilePreview(body: SizingProfilePreviewRequest | null) {
  return useQuery({
    queryKey: sizingKeys.preview(body),
    queryFn: () => optimizerApi.previewProfiles(body ?? { load: { kind: 'manual', samples: [] } }),
    enabled: body !== null,
    staleTime: Infinity,
  });
}

export function useSizingMutations() {
  const queryClient = useQueryClient();
  const stored = (study: SizingStudy) => {
    queryClient.setQueryData(sizingKeys.study(study.id), study);
    void queryClient.invalidateQueries({ queryKey: sizingKeys.studies });
    void queryClient.invalidateQueries({ queryKey: sizingKeys.checklist(study.id) });
  };
  return {
    create: useMutation({
      mutationFn: (body: SizingStudyWriteRequest) => optimizerApi.createStudy(body),
      onSuccess: stored,
    }),
    save: useMutation({
      mutationFn: ({ studyId, body }: { studyId: number; body: SizingStudyWriteRequest }) =>
        optimizerApi.replaceStudy(studyId, body),
      onSuccess: stored,
    }),
    run: useMutation({ mutationFn: (studyId: number) => optimizerApi.runStudy(studyId), onSuccess: stored }),
    remove: useMutation({
      mutationFn: (studyId: number) => optimizerApi.deleteStudy(studyId),
      onSuccess: () => void queryClient.invalidateQueries({ queryKey: sizingKeys.studies }),
    }),
  };
}
