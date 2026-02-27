import { create } from 'zustand';

const useResourceStore = create((set) => ({
    selectedResource: null,
    setSelectedResource: (resource) => set({ selectedResource: resource }),
    clearSelectedResource: () => set({ selectedResource: null }),

    // Bulk selection for batch operations
    selectedIds: new Set(),
    toggleSelection: (id) =>
        set((state) => {
            const next = new Set(state.selectedIds);
            next.has(id) ? next.delete(id) : next.add(id);
            return { selectedIds: next };
        }),
    clearSelection: () => set({ selectedIds: new Set() }),

    // View mode
    viewMode: 'grid', // 'grid' | 'list'
    setViewMode: (mode) => set({ viewMode: mode }),
}));

export default useResourceStore;
