<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Process;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;

/**
 * BpsPublicationEvaluatorController
 * Bridge Controller untuk menghubungkan Laravel di IndoGlobal Hosting
 * dengan Mesin Evaluasi Publikasi BPS (Python AI & Heuristic Engine).
 */
class BpsPublicationEvaluatorController extends Controller
{
    /**
     * Tampilkan Halaman Antarmuka Evaluasi Publikasi BPS
     */
    public function index()
    {
        return view('bps_evaluator', [
            'appName' => 'Sistem Evaluasi Publikasi BPS (KCDA, BRS, DDA)',
            'satkerDefault' => 'BPS Kabupaten Banggai Kepulauan (7201)'
        ]);
    }

    /**
     * Endpoint API Evaluasi PDF Tunggal
     */
    public function evaluateSingle(Request $request)
    {
        $request->validate([
            'pdf_file' => 'required|file|mimes:pdf|max:153600', // max 150MB
            'engine_mode' => 'nullable|string',
            'pub_type' => 'nullable|string',
            'custom_api_key' => 'nullable|string',
            'model_name' => 'nullable|string',
        ]);

        $pdfFile = $request->file('pdf_file');
        $pubType = $request->input('pub_type', 'kcda');
        $engineMode = $request->input('engine_mode', 'local_fast');
        $customApiKey = $request->input('custom_api_key', null);
        $modelName = $request->input('model_name', null);

        // OPSI A: Jika Python Engine berjalan sebagai background service / local API
        $pythonApiUrl = config('services.bps_python.url', 'http://127.0.0.1:8000');

        try {
            $response = Http::timeout(120)->attach(
                'pdf_file',
                file_get_contents($pdfFile->getRealPath()),
                $pdfFile->getClientOriginalName()
            )->post("{$pythonApiUrl}/api/analyze-upload", [
                'pub_type' => $pubType,
                'engine_mode' => $engineMode,
                'custom_api_key' => $customApiKey,
                'model_name' => $modelName,
            ]);

            if ($response->successful()) {
                return response()->json($response->json());
            }
        } catch (\Exception $e) {
            // Fallback ke Opsi B (CLI Subprocess) jika microservice offline
            return $this->evaluateViaSubprocess($pdfFile, $pubType, $engineMode, $customApiKey);
        }

        return response()->json([
            'success' => false,
            'message' => 'Gagal memproses evaluasi publikasi melalui mesin Python.'
        ], 500);
    }

    /**
     * Fallback Eksekusi Python via Subprocess (CLI exec) di IndoGlobal
     */
    protected function evaluateViaSubprocess($pdfFile, $pubType, $engineMode, $apiKey)
    {
        $tempPath = $pdfFile->store('temp_bps_eval');
        $realPath = Storage::path($tempPath);

        $pythonBin = config('services.bps_python.bin', 'python3');
        $scriptPath = base_path('python_engine/evaluate_cli.py');

        $cmd = [
            $pythonBin,
            $scriptPath,
            '--file', $realPath,
            '--pub-type', $pubType,
            '--engine', $engineMode,
        ];

        if (!empty($apiKey)) {
            $cmd[] = '--api-key';
            $cmd[] = $apiKey;
        }

        $result = Process::timeout(180)->run($cmd);

        // Bersihkan file temporer
        Storage::delete($tempPath);

        if ($result->successful()) {
            $json = json_decode($result->output(), true);
            return response()->json($json);
        }

        return response()->json([
            'success' => false,
            'error' => $result->errorOutput() ?: 'Eksekusi mesin evaluasi lokal gagal.'
        ], 500);
    }
}
