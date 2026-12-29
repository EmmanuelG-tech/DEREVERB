/* Interface Windows : choisit un fichier WAV puis lance traitement.py.
 *
 * Compilation (MinGW) :
 *   gcc interface.c -o interface.exe -municode -mwindows -lcomdlg32
 *
 * interface.exe et traitement.py doivent etre dans le meme dossier.
 */
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <commdlg.h>
#include <stdio.h>
#include <wchar.h>

#define PYTHON     L"python"      /* ou le chemin complet de python.exe */
#define ID_CHOISIR 1
#define ID_LANCER  2
#define WM_FINI    (WM_APP + 1)   /* envoye quand Python a termine */
#define TAILLE     1024

static wchar_t entree[TAILLE], sortie[TAILLE + 16];
static HWND b_choisir, b_lancer, texte;

/* Lance Python, attend la fin, renvoie son code de retour (-1 si introuvable). */
static int lancer_python(const wchar_t *in, const wchar_t *out, const wchar_t *mode)
{
    wchar_t script[TAILLE], cmd[4 * TAILLE];
    STARTUPINFOW si = { sizeof si };
    PROCESS_INFORMATION pi;
    DWORD code = 1;

    /* traitement.py est cherche a cote de l'executable */
    DWORD n = GetModuleFileNameW(NULL, script, TAILLE);
    if (n == 0 || n >= TAILLE) return -1;
    wchar_t *fin = wcsrchr(script, L'\\');
    if (!fin || (fin - script) + 16 > TAILLE) return -1;
    wcscpy(fin + 1, L"traitement.py");

    _snwprintf(cmd, 4 * TAILLE, L"%ls \"%ls\" \"%ls\" \"%ls\" %ls",
               PYTHON, script, in, out, mode);
    cmd[4 * TAILLE - 1] = 0;

    if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, CREATE_NO_WINDOW,
                        NULL, NULL, &si, &pi))
        return -1;
    WaitForSingleObject(pi.hProcess, INFINITE);
    GetExitCodeProcess(pi.hProcess, &code);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return (int)code;
}

/* Execute dans un thread a part, pour que la fenetre ne se fige pas. */
static DWORD WINAPI tache(LPVOID fenetre)
{
    int code = lancer_python(entree, sortie, L"souffle");
    PostMessageW((HWND)fenetre, WM_FINI, (WPARAM)code, 0);
    return 0;
}

static void choisir_fichier(HWND h)
{
    wchar_t choix[TAILLE] = L"";
    OPENFILENAMEW o = { sizeof o };
    o.hwndOwner = h;
    o.lpstrFilter = L"Fichiers WAV\0*.wav\0";
    o.lpstrFile = choix;
    o.nMaxFile = TAILLE;
    o.Flags = OFN_FILEMUSTEXIST | OFN_NOCHANGEDIR;
    if (!GetOpenFileNameW(&o)) return;

    wcscpy(entree, choix);
    wcscpy(sortie, choix);                       /* son.wav -> son_traite.wav */
    wchar_t *point = wcsrchr(sortie, L'.');
    wchar_t *dossier = wcsrchr(sortie, L'\\');
    if (point && point > dossier) *point = 0;
    wcscat(sortie, L"_traite.wav");
    SetWindowTextW(texte, entree);
    EnableWindow(b_lancer, TRUE);
}

static LRESULT CALLBACK evenements(HWND h, UINT msg, WPARAM w, LPARAM l)
{
    switch (msg) {
    case WM_CREATE:
        b_choisir = CreateWindowW(L"BUTTON", L"Choisir un fichier", WS_CHILD | WS_VISIBLE,
                                  20, 20, 180, 36, h, (HMENU)ID_CHOISIR, NULL, NULL);
        b_lancer = CreateWindowW(L"BUTTON", L"D\u00e9bruiter", WS_CHILD | WS_VISIBLE | WS_DISABLED,
                                 220, 20, 180, 36, h, (HMENU)ID_LANCER, NULL, NULL);
        texte = CreateWindowW(L"STATIC", L"Aucun fichier choisi", WS_CHILD | WS_VISIBLE,
                              20, 75, 440, 60, h, NULL, NULL, NULL);
        return 0;

    case WM_COMMAND:
        if (LOWORD(w) == ID_CHOISIR) choisir_fichier(h);
        if (LOWORD(w) == ID_LANCER) {
            EnableWindow(b_choisir, FALSE);
            EnableWindow(b_lancer, FALSE);
            SetWindowTextW(texte, L"Traitement en cours...");
            HANDLE t = CreateThread(NULL, 0, tache, h, 0, NULL);
            if (t) CloseHandle(t);
            else PostMessageW(h, WM_FINI, (WPARAM)-1, 0);
        }
        return 0;

    case WM_FINI:
        EnableWindow(b_choisir, TRUE);
        EnableWindow(b_lancer, TRUE);
        if ((int)w == 0)       SetWindowTextW(texte, sortie);
        else if ((int)w == -1) SetWindowTextW(texte, L"Python est introuvable.");
        else                   SetWindowTextW(texte, L"Le script Python a \u00e9chou\u00e9.");
        return 0;

    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(h, msg, w, l);
}

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prec, PWSTR args, int affichage)
{
    (void)prec; (void)args;
    WNDCLASSW c = {0};
    c.lpfnWndProc = evenements;
    c.hInstance = inst;
    c.hCursor = LoadCursor(NULL, IDC_ARROW);
    c.hbrBackground = (HBRUSH)(COLOR_BTNFACE + 1);
    c.lpszClassName = L"Dereverb";
    RegisterClassW(&c);

    HWND h = CreateWindowW(L"Dereverb", L"Dereverb", WS_OVERLAPPEDWINDOW,
                           CW_USEDEFAULT, CW_USEDEFAULT, 500, 190, NULL, NULL, inst, NULL);
    if (!h) return 1;
    ShowWindow(h, affichage);

    MSG m;
    while (GetMessageW(&m, NULL, 0, 0) > 0) {
        TranslateMessage(&m);
        DispatchMessageW(&m);
    }
    return 0;
}
