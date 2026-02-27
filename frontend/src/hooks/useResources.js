import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { fetchResources, fetchResource, createResource, deleteResource, triggerScout, triggerAnalysis } from '../api/client';
import useFilterStore from '../store/filterStore';

export function useResources() {
    const { resourceType, source, status, tag, page } = useFilterStore();

    return useQuery({
        queryKey: ['resources', { resourceType, source, status, tag, page }],
        queryFn: () =>
            fetchResources({
                resource_type: resourceType,
                source,
                status,
                tag,
                page,
                page_size: 20,
            }),
    });
}

export function useResource(id) {
    return useQuery({
        queryKey: ['resource', id],
        queryFn: () => fetchResource(id),
        enabled: !!id,
    });
}

export function useCreateResource() {
    const qc = useQueryClient();
    return useMutation({
        mutationFn: createResource,
        onSuccess: () => qc.invalidateQueries({ queryKey: ['resources'] }),
    });
}

export function useDeleteResource() {
    const qc = useQueryClient();
    return useMutation({
        mutationFn: deleteResource,
        onSuccess: () => qc.invalidateQueries({ queryKey: ['resources'] }),
    });
}

export function useTriggerScout() {
    const qc = useQueryClient();
    return useMutation({
        mutationFn: triggerScout,
        onSuccess: () => {
            setTimeout(() => qc.invalidateQueries({ queryKey: ['resources'] }), 5000);
        },
    });
}

export function useTriggerAnalysis() {
    return useMutation({ mutationFn: triggerAnalysis });
}
