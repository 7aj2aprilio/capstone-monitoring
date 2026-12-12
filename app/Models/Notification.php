<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\MorphTo;

class Notification extends Model
{
    use HasFactory;

    public const TYPE_LABELS = [
        'DOCUMENT_DISPOSITION' => 'Disposisi dokumen',
        'DOCUMENT_RETURNED' => 'Dokumen dikembalikan',
        'DOCUMENT_APPROVED' => 'Dokumen disetujui',
        'DOCUMENT_REJECTED' => 'Dokumen ditolak',
        'DOCUMENT_COMPLETED' => 'Dokumen selesai',
    ];

    protected $fillable = [
        'type',
        'notifiable_type',
        'notifiable_id',
        'document_id',
        'document_workflow_id',
        'data',
        'read_at',
    ];

    protected function casts(): array
    {
        return [
            'data' => 'array',
            'read_at' => 'datetime',
        ];
    }

    public function notifiable(): MorphTo
    {
        return $this->morphTo();
    }

    public function document(): BelongsTo
    {
        return $this->belongsTo(Document::class);
    }

    public function documentWorkflow(): BelongsTo
    {
        return $this->belongsTo(DocumentWorkflow::class);
    }

    public function markAsRead(): void
    {
        if (is_null($this->read_at)) {
            $this->update(['read_at' => now()]);
        }
    }

    public function isRead(): bool
    {
        return !is_null($this->read_at);
    }

    public static function createDispositionNotification(Document $document, DocumentWorkflow $workflow, Unit $targetUnit): void
    {
        foreach (User::where('unit_id', $targetUnit->id)->get() as $user) {
            static::notifyUser($user, 'DOCUMENT_DISPOSITION', $document, $workflow, $targetUnit);
        }
    }

    public static function createReturnNotification(Document $document, DocumentWorkflow $workflow, Unit $targetUnit): void
    {
        foreach (User::where('unit_id', $targetUnit->id)->get() as $user) {
            static::notifyUser($user, 'DOCUMENT_RETURNED', $document, $workflow, $targetUnit);
        }
    }

    /**
     * Notifikasi dibuat per akun saat disposisi/return dikirim. Akun yang baru
     * terdaftar (atau unitnya baru diatur) setelah itu tidak ikut menerima, padahal
     * dokumen masih menunggu konfirmasi unitnya. Sinkronisasi ini melengkapi
     * notifikasi untuk semua dokumen yang saat ini menunggu konfirmasi unit pengguna.
     */
    public static function syncPendingForUser(User $user): void
    {
        if (!$user->unit_id) {
            return;
        }

        $pending = DocumentWorkflow::query()
            ->where('to_unit_id', $user->unit_id)
            ->where('status', DocumentWorkflow::STATUS_MENUNGGU_KONFIRMASI)
            ->whereIn('direction', [DocumentWorkflow::DIRECTION_SENT, DocumentWorkflow::DIRECTION_RETURNED])
            // hanya workflow terakhir dari tiap dokumen
            ->whereRaw('id = (select max(w2.id) from document_workflows w2 where w2.document_id = document_workflows.document_id)')
            ->whereNotExists(fn ($q) => $q->selectRaw('1')
                ->from('notifications')
                ->whereColumn('notifications.document_workflow_id', 'document_workflows.id')
                ->where('notifications.notifiable_type', $user->getMorphClass())
                ->where('notifications.notifiable_id', $user->id))
            ->with(['document', 'fromUnit', 'toUnit'])
            ->get();

        foreach ($pending as $workflow) {
            if (!$workflow->document || !$workflow->toUnit) {
                continue;
            }
            $type = $workflow->direction === DocumentWorkflow::DIRECTION_RETURNED ? 'DOCUMENT_RETURNED' : 'DOCUMENT_DISPOSITION';
            static::notifyUser($user, $type, $workflow->document, $workflow, $workflow->toUnit);
        }
    }

    /**
     * Informasi ke unit pengirim dokumen saat unit lain menyetujui, menolak,
     * atau menyelesaikan dokumennya. Tidak dikirim bila pelakunya unit pengirim sendiri.
     */
    public static function createStatusNotification(Document $document, DocumentWorkflow $workflow, string $type): void
    {
        $senderUnit = $document->senderUnit;
        if (!$senderUnit || (int) $workflow->from_unit_id === (int) $senderUnit->id) {
            return;
        }

        foreach (User::where('unit_id', $senderUnit->id)->get() as $user) {
            static::notifyUser($user, $type, $document, $workflow, $senderUnit);
        }
    }

    private static function notifyUser(User $user, string $type, Document $document, DocumentWorkflow $workflow, Unit $targetUnit): void
    {
        $fromUnit = $workflow->fromUnit?->name;
        $number = $document->document_number;
        $message = match ($type) {
            'DOCUMENT_RETURNED' => "Dokumen \"{$number}\" dikembalikan (Return) dari {$fromUnit} ke {$targetUnit->name}. Alasan: {$workflow->note}",
            'DOCUMENT_APPROVED' => "Dokumen \"{$number}\" disetujui (Approved) oleh {$fromUnit}.",
            'DOCUMENT_REJECTED' => "Dokumen \"{$number}\" ditolak (Rejected) oleh {$fromUnit}. Alasan: {$workflow->note}",
            'DOCUMENT_COMPLETED' => "Dokumen \"{$number}\" telah diselesaikan (Done) oleh {$fromUnit}.",
            default => "Dokumen \"{$number}\" didisposisikan dari {$fromUnit} ke {$targetUnit->name}. Silakan konfirmasi penerimaan.",
        };

        static::create([
            'type' => $type,
            'notifiable_type' => $user->getMorphClass(),
            'notifiable_id' => $user->id,
            'document_id' => $document->id,
            'document_workflow_id' => $workflow->id,
            'data' => [
                'document_number' => $document->document_number,
                'subject' => $document->subject,
                'from_unit' => $fromUnit,
                'to_unit' => $targetUnit->name,
                'message' => $message,
            ],
        ]);
    }
}