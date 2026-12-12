<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class Attachment extends Model
{
    use HasFactory;

    protected $fillable = [
        'document_id',
        'file_name',
        'file_path',
        'file_type',
        'file_size',
        'uploaded_by',
    ];

    /** Hapus lampiran: pengunggah file, atau unit pengirim/pembuat dokumen. */
    public function canBeDeletedBy(?User $user): bool
    {
        if (!$user) {
            return false;
        }

        return (int) $this->uploaded_by === (int) $user->id
            || (bool) $this->document?->canBeEditedBy($user);
    }

    public function document(): BelongsTo
    {
        return $this->belongsTo(Document::class);
    }
}
