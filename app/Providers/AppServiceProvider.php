<?php

namespace App\Providers;

use App\Models\Notification;
use Illuminate\Support\Facades\View;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        //
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        // Lengkapi notifikasi dokumen yang menunggu konfirmasi unit pengguna
        // sebelum lonceng notifikasi menghitung jumlah belum dibaca.
        View::composer('layouts.app', function () {
            if ($user = auth()->user()) {
                Notification::syncPendingForUser($user);
            }
        });
    }
}
