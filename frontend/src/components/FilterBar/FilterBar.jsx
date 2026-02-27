import { Search, X } from 'lucide-react';
import useFilterStore from '../../store/filterStore';

const RESOURCE_TYPES = ['paper', 'tool', 'model', 'dataset', 'framework', 'article'];
const SOURCES = ['arxiv', 'github', 'huggingface', 'producthunt', 'rss'];
const STATUSES = ['new', 'analyzed', 'content_ready', 'published'];

export default function FilterBar() {
    const {
        searchQuery, setSearchQuery,
        resourceType, setResourceType,
        source, setSource,
        status, setStatus,
        resetFilters,
    } = useFilterStore();

    const hasFilters = searchQuery || resourceType || source || status;

    return (
        <div className="glass-card p-4 mb-6 animate-fade-in">
            <div className="flex flex-wrap items-center gap-3">
                {/* Search */}
                <div className="relative flex-1 min-w-[220px]">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-surface-200/40" />
                    <input
                        type="text"
                        placeholder="Search resources…"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="input-field pl-10"
                    />
                </div>

                {/* Type filter */}
                <select
                    value={resourceType || ''}
                    onChange={(e) => setResourceType(e.target.value || null)}
                    className="input-field w-auto min-w-[130px] cursor-pointer"
                >
                    <option value="">All types</option>
                    {RESOURCE_TYPES.map((t) => (
                        <option key={t} value={t}>{t}</option>
                    ))}
                </select>

                {/* Source filter */}
                <select
                    value={source || ''}
                    onChange={(e) => setSource(e.target.value || null)}
                    className="input-field w-auto min-w-[130px] cursor-pointer"
                >
                    <option value="">All sources</option>
                    {SOURCES.map((s) => (
                        <option key={s} value={s}>{s}</option>
                    ))}
                </select>

                {/* Status filter */}
                <select
                    value={status || ''}
                    onChange={(e) => setStatus(e.target.value || null)}
                    className="input-field w-auto min-w-[130px] cursor-pointer"
                >
                    <option value="">All statuses</option>
                    {STATUSES.map((s) => (
                        <option key={s} value={s}>{s.replace('_', ' ')}</option>
                    ))}
                </select>

                {/* Reset */}
                {hasFilters && (
                    <button onClick={resetFilters} className="btn-ghost flex items-center gap-1.5 text-sm">
                        <X className="w-3.5 h-3.5" /> Clear
                    </button>
                )}
            </div>
        </div>
    );
}
