<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Support\Facades\DB;

return new class extends Migration
{
    private const OLD = 'Surat Kesangupan';
    private const NEW = 'Surat Kesanggupan';

    public function up(): void
    {
        $this->rename(self::OLD, self::NEW);
    }

    public function down(): void
    {
        $this->rename(self::NEW, self::OLD);
    }

    private function rename(string $from, string $to): void
    {
        if (DB::table('document_types')->where('name', $to)->exists()) {
            return;
        }

        DB::table('document_types')->where('name', $from)->update([
            'name' => $to,
            'updated_at' => now(),
        ]);
    }
};
