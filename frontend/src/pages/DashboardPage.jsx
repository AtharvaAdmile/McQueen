import { useState } from 'react';
import { Plus, Radar, Sparkles } from 'lucide-react';
import { useResources, useTriggerScout, useTriggerAnalysis } from '../hooks/useResources';
import FilterBar from '../components/FilterBar/FilterBar';
import ResourceCard from '../components/ResourceCard/ResourceCard';
import DashboardStats from '../components/Dashboard/DashboardStats';
import AddResource from '../components/AddResource/AddResource';
import { Spinner, EmptyState } from '../components/common/UIComponents';

export default function DashboardPage() {
    const [showAdd, setShowAdd] = useState(false);
    const { data, isLoading, error } = useResources();
    const scout = useTriggerScout();
    const analyze = useTriggerAnalysis();

    return (
        <div className="p-6 lg:p-8 max-w-7xl mx-auto">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
                <div>
                    <h1 className="text-2xl font-bold gradient-text">Research Dashboard</h1>
                    <p className="text-sm text-surface-200/50 mt-1">Discover and track the latest AI/ML resources</p>
                </div>
                <div className="flex items-center gap-2">
                    <button
                        onClick={() => scout.mutate({})}
                        disabled={scout.isPending}
                        className="btn-ghost flex items-center gap-2 text-sm"
                    >
                        <Radar className="w-4 h-4" />
                        {scout.isPending ? 'Scouting…' : 'Run Scout'}
                    </button>
                    <button
                        onClick={() => analyze.mutate({})}
                        disabled={analyze.isPending}
                        className="btn-ghost flex items-center gap-2 text-sm"
                    >
                        <Sparkles className="w-4 h-4" />
                        {analyze.isPending ? 'Analyzing…' : 'Analyze All'}
                    </button>
                    <button onClick={() => setShowAdd(true)} className="btn-primary flex items-center gap-2 text-sm">
                        <Plus className="w-4 h-4" /> Add Resource
                    </button>
                </div>
            </div>

            {/* Stats */}
            <DashboardStats data={data} />

            {/* Filters */}
            <FilterBar />

            {/* Resource Grid */}
            {isLoading ? (
                <div className="flex justify-center py-20"><Spinner size="lg" /></div>
            ) : error ? (
                <EmptyState title="Failed to load resources" description={error.message} />
            ) : data?.items?.length === 0 ? (
                <EmptyState
                    title="No resources yet"
                    description="Start by clicking 'Run Scout' to discover AI/ML resources, or add one manually."
                    action={
                        <button onClick={() => setShowAdd(true)} className="btn-primary text-sm">
                            <Plus className="w-4 h-4 inline mr-1" /> Add your first resource
                        </button>
                    }
                />
            ) : (
                <>
                    <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                        {data.items.map((resource) => (
                            <ResourceCard key={resource.id} resource={resource} />
                        ))}
                    </div>

                    {/* Pagination */}
                    {data.total > data.page_size && (
                        <div className="flex justify-center mt-8">
                            <p className="text-xs text-surface-200/40">
                                Showing {data.items.length} of {data.total} resources
                            </p>
                        </div>
                    )}
                </>
            )}

            {/* Add Modal */}
            {showAdd && <AddResource onClose={() => setShowAdd(false)} />}
        </div>
    );
}
