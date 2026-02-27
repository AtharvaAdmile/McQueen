import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { PenTool, Filter } from 'lucide-react';
import { fetchContentIdeas, updateContentIdea } from '../api/client';
import ContentCard from '../components/ContentPipeline/ContentCard';
import { Spinner, EmptyState } from '../components/common/UIComponents';

const PLATFORMS = ['twitter', 'linkedin', 'medium'];

export default function ContentPipelinePage() {
    const [platform, setPlatform] = useState(null);
    const qc = useQueryClient();

    const { data, isLoading } = useQuery({
        queryKey: ['content-ideas', platform],
        queryFn: () => fetchContentIdeas({ platform, page_size: 50 }),
    });

    const updateMutation = useMutation({
        mutationFn: ({ id, payload }) => updateContentIdea(id, payload),
        onSuccess: () => qc.invalidateQueries({ queryKey: ['content-ideas'] }),
    });

    return (
        <div className="p-6 lg:p-8 max-w-7xl mx-auto">
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
                <div>
                    <h1 className="text-2xl font-bold gradient-text">Content Pipeline</h1>
                    <p className="text-sm text-surface-200/50 mt-1">Manage AI-generated content across platforms</p>
                </div>
            </div>

            {/* Platform tabs */}
            <div className="flex items-center gap-2 mb-6">
                <button
                    onClick={() => setPlatform(null)}
                    className={`btn-ghost text-sm ${!platform ? 'bg-white/10 text-white' : ''}`}
                >
                    All
                </button>
                {PLATFORMS.map((p) => (
                    <button
                        key={p}
                        onClick={() => setPlatform(p)}
                        className={`btn-ghost text-sm capitalize ${platform === p ? 'bg-white/10 text-white' : ''}`}
                    >
                        {p}
                    </button>
                ))}
            </div>

            {/* Content grid */}
            {isLoading ? (
                <div className="flex justify-center py-20"><Spinner size="lg" /></div>
            ) : data?.items?.length === 0 ? (
                <EmptyState
                    icon={PenTool}
                    title="No content ideas yet"
                    description="Generate content from the resource detail page to see ideas here."
                />
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                    {data.items.map((idea) => (
                        <ContentCard
                            key={idea.id}
                            idea={idea}
                            onUpdate={(id, payload) => updateMutation.mutate({ id, payload })}
                        />
                    ))}
                </div>
            )}
        </div>
    );
}
