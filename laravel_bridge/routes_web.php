<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\BpsPublicationEvaluatorController;

/*
|--------------------------------------------------------------------------
| BPS Publication Evaluator Routes (Laravel Integration)
|--------------------------------------------------------------------------
| Salin route berikut ke dalam routes/web.php pada proyek Laravel Anda.
*/

Route::prefix('bps-evaluator')->group(function () {
    Route::get('/', [BpsPublicationEvaluatorController::class, 'index'])->name('bps.evaluator.index');
    Route::post('/analyze-upload', [BpsPublicationEvaluatorController::class, 'evaluateSingle'])->name('bps.evaluator.analyze');
    Route::post('/analyze-batch', [BpsPublicationEvaluatorController::class, 'evaluateBatch'])->name('bps.evaluator.batch');
});
