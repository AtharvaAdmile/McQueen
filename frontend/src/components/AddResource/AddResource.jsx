import { useState } from 'react';
import { Plus, X } from 'lucide-react';
import { useCreateResource } from '../../hooks/useResources';

const TYPES = ['paper', 'tool', 'model', 'dataset', 'framework', 'article', 'other'];

export default function AddResource({ onClose }) {
    const createMutation = useCreateResource();
    const [form, setForm] = useState({
        title: '',
        url: '',
        source: '',
        resource_type: 'other',
        description: '',
        tag_names: '',
    });

    const handleSubmit = async (e) => {
        e.preventDefault();
        await createMutation.mutateAsync({
            ...form,
            tag_names: form.tag_names ? form.tag_names.split(',').map((t) => t.trim()) : [],
        });
        onClose?.();
    };

    const set = (field) => (e) => setForm((prev) => ({ ...prev, [field]: e.target.value }));

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm animate-fade-in">
            <div className="glass-card w-full max-w-lg p-6 mx-4 animate-slide-up">
                <div className="flex items-center justify-between mb-5">
                    <h2 className="text-lg font-bold gradient-text">Add Resource</h2>
                    <button onClick={onClose} className="text-surface-200/40 hover:text-white transition-colors">
                        <X className="w-5 h-5" />
                    </button>
                </div>

                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block text-xs font-medium text-surface-200/70 mb-1">Title *</label>
                        <input value={form.title} onChange={set('title')} required className="input-field" placeholder="Resource title" />
                    </div>

                    <div>
                        <label className="block text-xs font-medium text-surface-200/70 mb-1">URL *</label>
                        <input value={form.url} onChange={set('url')} required type="url" className="input-field" placeholder="https://…" />
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                        <div>
                            <label className="block text-xs font-medium text-surface-200/70 mb-1">Source *</label>
                            <input value={form.source} onChange={set('source')} required className="input-field" placeholder="arxiv, github…" />
                        </div>
                        <div>
                            <label className="block text-xs font-medium text-surface-200/70 mb-1">Type</label>
                            <select value={form.resource_type} onChange={set('resource_type')} className="input-field cursor-pointer">
                                {TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
                            </select>
                        </div>
                    </div>

                    <div>
                        <label className="block text-xs font-medium text-surface-200/70 mb-1">Description</label>
                        <textarea value={form.description} onChange={set('description')} rows={3} className="input-field resize-none" placeholder="Brief description…" />
                    </div>

                    <div>
                        <label className="block text-xs font-medium text-surface-200/70 mb-1">Tags (comma-separated)</label>
                        <input value={form.tag_names} onChange={set('tag_names')} className="input-field" placeholder="NLP, transformers, LLM" />
                    </div>

                    <div className="flex justify-end gap-2 pt-2">
                        <button type="button" onClick={onClose} className="btn-ghost">Cancel</button>
                        <button type="submit" disabled={createMutation.isPending} className="btn-primary flex items-center gap-2">
                            <Plus className="w-4 h-4" />
                            {createMutation.isPending ? 'Adding…' : 'Add Resource'}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}
