<?php

namespace App\Services;

use App\Models\DocumentType;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Throwable;

/**
 * Klien untuk layanan AI (FastAPI: OCR Tesseract + klasifikasi IndoBERT).
 *
 * Hanya MENGUSULKAN isi form. Tidak menyimpan apa pun ke database dan tidak
 * menyentuh workflow. Semua kegagalan dikembalikan sebagai ['ok' => false]
 * agar form tetap bisa diisi manual (PRD FR-8, NFR-6).
 */
class AiExtractionService
{
    public const FIELDS = ['nomor_dokumen', 'tanggal', 'perihal'];

    /**
     * Alias label dari versi model tertentu ke nama kanonik di tabel document_types.
     */
    private const LABEL_ALIASES = [
        'BAPP/BAUT/BAST/BA Lainnya' => 'BAPP/BAUT/BAST/Berita Acara Lainnya',
    ];

    private const ERROR_MESSAGES = [
        'unsupported_format' => 'Format file tidak didukung. Gunakan PDF, JPG, atau PNG.',
        'corrupt_file' => 'File rusak atau tidak dapat dibuka.',
        'file_too_large' => 'Ukuran file melebihi batas 10 MB.',
        'no_text' => 'Teks pada dokumen tidak dapat dibaca. Silakan isi manual.',
        'timeout' => 'Pemrosesan dokumen terlalu lama. Silakan isi manual.',
        'model_error' => 'Model AI sedang bermasalah. Silakan isi manual.',
        'unauthorized' => 'Layanan AI menolak akses (API key tidak valid).',
    ];

    public function extract(UploadedFile $file): array
    {
        $config = config('services.ai');

        try {
            $response = Http::timeout($config['timeout'])
                ->acceptJson()
                ->withHeaders(array_filter(['X-API-Key' => $config['key']]))
                ->attach('file', fopen($file->getRealPath(), 'r'), $file->getClientOriginalName())
                ->post($config['url'].'/extract');
        } catch (ConnectionException $e) {
            Log::warning('AI service unreachable', ['error' => $e->getMessage()]);

            return $this->failure('Layanan AI tidak tersedia, silakan isi manual.', 'unavailable');
        } catch (Throwable $e) {
            Log::error('AI service call failed', ['error' => $e->getMessage()]);

            return $this->failure('Terjadi kesalahan saat menghubungi layanan AI. Silakan isi manual.', 'unavailable');
        }

        if ($response->failed()) {
            $code = $response->json('error.code') ?? 'http_'.$response->status();
            $message = self::ERROR_MESSAGES[$code]
                ?? $response->json('error.message')
                ?? 'Layanan AI mengembalikan kesalahan. Silakan isi manual.';

            return $this->failure($message, $code);
        }

        return $this->normalize((array) $response->json());
    }

    /**
     * Rapikan respons AI dan petakan label klasifikasi ke document_type_id
     * berdasarkan NAMA di tabel document_types (sumber kebenaran label).
     */
    public function normalize(array $payload): array
    {
        $fields = [];
        foreach (self::FIELDS as $name) {
            $field = $payload['fields'][$name] ?? null;
            $status = in_array($field['status'] ?? null, ['ok', 'not_available', 'failed'], true)
                ? $field['status']
                : 'failed';
            $value = $status === 'ok' ? ($field['value'] ?? null) : null;

            if ($name === 'tanggal' && $value !== null && ! $this->isValidDate($value)) {
                [$status, $value] = ['failed', null];
            }

            $fields[$name] = ['value' => $value, 'status' => $value === null && $status === 'ok' ? 'failed' : $status];
        }

        $classification = null;
        if (! empty($payload['classification']['label'])) {
            $types = DocumentType::query()->pluck('id', 'name');
            $label = $this->resolveLabel((string) $payload['classification']['label']);
            $confidence = (float) ($payload['classification']['confidence'] ?? 0);

            $classification = [
                'label' => $label,
                'confidence' => round($confidence, 4),
                'document_type_id' => $types[$label] ?? null,
                'low_confidence' => $confidence < config('services.ai.low_confidence'),
                'top_k' => collect($payload['classification']['top_k'] ?? [])
                    ->take(3)
                    ->map(function ($item) use ($types) {
                        $itemLabel = $this->resolveLabel((string) ($item['label'] ?? ''));

                        return [
                            'label' => $itemLabel,
                            'score' => round((float) ($item['score'] ?? 0), 4),
                            'document_type_id' => $types[$itemLabel] ?? null,
                        ];
                    })
                    ->values()
                    ->all(),
            ];
        }

        return [
            'ok' => true,
            'document_id' => $payload['document_id'] ?? null,
            'model_version' => $payload['model_version'] ?? null,
            'fields' => $fields,
            'classification' => $classification,
        ];
    }

    private function resolveLabel(string $label): string
    {
        return self::LABEL_ALIASES[$label] ?? $label;
    }

    private function isValidDate(string $value): bool
    {
        if (! preg_match('/^(\d{4})-(\d{2})-(\d{2})$/', $value, $m)) {
            return false;
        }

        return checkdate((int) $m[2], (int) $m[3], (int) $m[1]);
    }

    private function failure(string $message, string $code): array
    {
        return ['ok' => false, 'code' => $code, 'message' => $message];
    }
}
