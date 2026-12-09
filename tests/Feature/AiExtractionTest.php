<?php

namespace Tests\Feature;

use App\Models\Document;
use App\Models\DocumentType;
use App\Models\DocumentWorkflow;
use App\Models\Unit;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Storage;
use Tests\TestCase;

class AiExtractionTest extends TestCase
{
    use RefreshDatabase;

    private User $user;

    protected function setUp(): void
    {
        parent::setUp();

        config(['services.ai.url' => 'http://ai.test', 'services.ai.key' => 'secret']);

        $unit = Unit::query()->create(['name' => 'BUSINESS SUPPORT & RISK MANAGEMENT']);
        $this->user = User::factory()->create(['unit_id' => $unit->id]);
        DocumentType::query()->create(['name' => 'SPH']);
        DocumentType::query()->create(['name' => 'SPPH/Undangan']);
    }

    private function aiPayload(array $overrides = []): array
    {
        return array_replace_recursive([
            'document_id' => 'abc',
            'model_version' => 'test',
            'fields' => [
                'nomor_dokumen' => ['value' => '123/HK.810/GSD-R3/XI/2026', 'status' => 'ok'],
                'tanggal' => ['value' => '2026-11-17', 'status' => 'ok'],
                'perihal' => ['value' => null, 'status' => 'not_available'],
            ],
            'classification' => [
                'label' => 'SPH',
                'confidence' => 0.91,
                'top_k' => [
                    ['label' => 'SPH', 'score' => 0.91],
                    ['label' => 'SPPH/Undangan', 'score' => 0.05],
                ],
            ],
            'ocr_text_raw' => '...',
            'ocr_text_clean' => '...',
        ], $overrides);
    }

    private function postFile(string $name = 'sph.pdf', string $mime = 'application/pdf')
    {
        return $this->actingAs($this->user)->postJson(route('documents.ai-extract'), [
            'file' => UploadedFile::fake()->create($name, 100, $mime),
        ]);
    }

    public function test_successful_extraction_maps_label_to_document_type_id(): void
    {
        Http::fake(['ai.test/extract' => Http::response($this->aiPayload())]);

        $sph = DocumentType::query()->where('name', 'SPH')->value('id');

        $this->postFile()
            ->assertOk()
            ->assertJsonPath('ok', true)
            ->assertJsonPath('fields.nomor_dokumen.value', '123/HK.810/GSD-R3/XI/2026')
            ->assertJsonPath('fields.tanggal.value', '2026-11-17')
            ->assertJsonPath('fields.perihal.status', 'not_available')
            ->assertJsonPath('classification.document_type_id', $sph)
            ->assertJsonPath('classification.low_confidence', false)
            ->assertJsonMissingPath('ocr_text_raw');

        Http::assertSent(fn ($request) => $request->hasHeader('X-API-Key', 'secret')
            && $request->url() === 'http://ai.test/extract');
    }

    public function test_extraction_does_not_create_any_document(): void
    {
        Http::fake(['ai.test/extract' => Http::response($this->aiPayload())]);

        $this->postFile()->assertOk();

        $this->assertDatabaseCount('documents', 0);
        $this->assertDatabaseCount('document_workflows', 0);
    }

    public function test_invalid_date_from_ai_is_marked_failed(): void
    {
        Http::fake(['ai.test/extract' => Http::response($this->aiPayload([
            'fields' => ['tanggal' => ['value' => '2026-02-31', 'status' => 'ok']],
        ]))]);

        $this->postFile()
            ->assertOk()
            ->assertJsonPath('fields.tanggal.status', 'failed')
            ->assertJsonPath('fields.tanggal.value', null);
    }

    public function test_unknown_label_and_low_confidence_are_flagged(): void
    {
        Http::fake(['ai.test/extract' => Http::response($this->aiPayload([
            'classification' => ['label' => 'Label Asing', 'confidence' => 0.3],
        ]))]);

        $this->postFile()
            ->assertOk()
            ->assertJsonPath('classification.document_type_id', null)
            ->assertJsonPath('classification.low_confidence', true);
    }

    public function test_ba_lainnya_alias_maps_to_berita_acara_lainnya(): void
    {
        $canonical = DocumentType::query()->create(['name' => 'BAPP/BAUT/BAST/Berita Acara Lainnya']);

        Http::fake(['ai.test/extract' => Http::response($this->aiPayload([
            'classification' => [
                'label' => 'BAPP/BAUT/BAST/BA Lainnya',
                'confidence' => 0.88,
                'top_k' => [
                    ['label' => 'BAPP/BAUT/BAST/BA Lainnya', 'score' => 0.88],
                    ['label' => 'SPH', 'score' => 0.08],
                ],
            ],
        ]))]);

        $this->postFile()
            ->assertOk()
            ->assertJsonPath('classification.label', 'BAPP/BAUT/BAST/Berita Acara Lainnya')
            ->assertJsonPath('classification.document_type_id', $canonical->id)
            ->assertJsonPath('classification.top_k.0.label', 'BAPP/BAUT/BAST/Berita Acara Lainnya')
            ->assertJsonPath('classification.top_k.0.document_type_id', $canonical->id);
    }

    public function test_service_unavailable_returns_friendly_failure(): void
    {
        Http::fake(fn () => throw new ConnectionException('Connection refused'));

        $this->postFile()
            ->assertOk()
            ->assertJsonPath('ok', false)
            ->assertJsonPath('code', 'unavailable');
    }

    public function test_service_error_code_is_translated(): void
    {
        Http::fake(['ai.test/extract' => Http::response(
            ['error' => ['code' => 'corrupt_file', 'message' => 'x']], 400
        )]);

        $this->postFile()
            ->assertOk()
            ->assertJsonPath('ok', false)
            ->assertJsonPath('code', 'corrupt_file')
            ->assertJsonPath('message', 'File rusak atau tidak dapat dibuka.');
    }

    public function test_unsupported_format_is_rejected_before_calling_ai(): void
    {
        Http::fake();

        $this->postFile('dokumen.docx', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            ->assertStatus(422)
            ->assertJsonPath('ok', false);

        Http::assertNothingSent();
    }

    public function test_guest_cannot_call_ai_extract(): void
    {
        $this->postJson(route('documents.ai-extract'), [
            'file' => UploadedFile::fake()->create('a.pdf', 10, 'application/pdf'),
        ])->assertUnauthorized();
    }

    public function test_create_page_renders_ai_panel_and_document_date_field(): void
    {
        $this->actingAs($this->user)->get(route('documents.create'))
            ->assertOk()
            ->assertSee('id="aiPanel"', false)
            ->assertSee('name="document_date"', false)
            ->assertSee(json_encode(route('documents.ai-extract')), false);
    }

    public function test_store_saves_document_date_and_keeps_initial_workflow(): void
    {
        Storage::fake('local');
        $sph = DocumentType::query()->where('name', 'SPH')->value('id');

        $this->actingAs($this->user)->post(route('documents.store'), [
            'document_number' => '123/HK.810/GSD-R3/XI/2026',
            'document_date' => '2026-11-17',
            'subject' => 'Penawaran Harga',
            'document_type_id' => $sph,
            'initial_pic' => 'Sinta',
            'attachments' => [UploadedFile::fake()->create('sph.pdf', 100, 'application/pdf')],
        ])->assertRedirect();

        $document = Document::query()->firstOrFail();
        $this->assertSame('2026-11-17', $document->document_date->format('Y-m-d'));
        $this->assertSame(DocumentWorkflow::STATUS_ON_PROCESS, $document->latestWorkflow->status);
        $this->assertNotNull($document->received_at);
    }
}
