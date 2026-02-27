import { create } from 'zustand';

const useFilterStore = create((set) => ({
    searchQuery: '',
    setSearchQuery: (q) => set({ searchQuery: q }),

    resourceType: null,
    setResourceType: (type) => set({ resourceType: type }),

    source: null,
    setSource: (source) => set({ source: source }),

    status: null,
    setStatus: (status) => set({ status: status }),

    tag: null,
    setTag: (tag) => set({ tag: tag }),

    page: 1,
    setPage: (page) => set({ page }),

    resetFilters: () =>
        set({
            searchQuery: '',
            resourceType: null,
            source: null,
            status: null,
            tag: null,
            page: 1,
        }),
}));

export default useFilterStore;
