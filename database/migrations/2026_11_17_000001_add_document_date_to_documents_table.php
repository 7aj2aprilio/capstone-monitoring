<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('documents', function (Blueprint $table) {
            // Tanggal yang tertulis pada dokumen (hasil OCR / input manual).
            // Berbeda dengan received_at (tanggal masuk) yang dipakai untuk aging.
            $table->date('document_date')->nullable()->after('received_at');
        });
    }

    public function down(): void
    {
        Schema::table('documents', function (Blueprint $table) {
            $table->dropColumn('document_date');
        });
    }
};
