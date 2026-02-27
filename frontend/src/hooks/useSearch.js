import { useQuery } from '@tanstack/react-query';
import { searchResources } from '../api/client';

export function useSearch(query, options = {}) {
    return useQuery({
        queryKey: ['search', query, options],
        queryFn: () =>
            searchResources({ q: query, ...options }),
        enabled: !!query && query.length >= 2,
        staleTime: 10_000,
    });
}
