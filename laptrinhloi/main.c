
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <time.h>
#include "filter.h"
#include "df.h"
#include "tf.h"

// Tao tin hieu dau vao
int generate_signal(double *x, int N, int type) {
    double A, f, fs;

    if (type == 1) {
        // Tin hieu xung
        for (int n = 0; n < N; n++) {
            x[n] = (n == 0) ? 1.0 : 0.0;
        }
    }
    else if (type == 2) {
        // Tin hieu buoc
        for (int n = 0; n < N; n++) {
            x[n] = 1.0;
        }
    }
    else if (type == 3) {
        // Tin hieu sin
        printf("Nhap bien do A: ");
        scanf("%lf", &A);

        printf("Nhap tan so f (Hz): ");
        scanf("%lf", &f);

        printf("Nhap tan so lay mau fs (Hz): ");
        scanf("%lf", &fs);

        if (fs <= 0 || f < 0 || f > fs / 2) {
            printf("Tan so khong hop le!\n");
            return -1;
        }

        for (int n = 0; n < N; n++) {
            x[n] = A * sin(2.0 * acos(-1.0) * f * n / fs);
        }
    }
    else if (type == 4) {
        // Tin hieu nhieu ngau nhien
        printf("Nhap bien do nhieu A: ");
        scanf("%lf", &A);

        if (A < 0) {
            printf("Bien do khong hop le!\n");
            return -1;
        }

        for (int n = 0; n < N; n++) {
            x[n] = A * (2.0 * rand() / RAND_MAX - 1.0);
        }
    }
    else if (type == 5) {
        // Nhap day mau thu cong
        for (int n = 0; n < N; n++) {
            printf("x[%d] = ", n);
            scanf("%lf", &x[n]);
        }
    }
    else {
        return -1;
    }

    return 0;
}

// Xu ly va xuat CSV theo Direct Form II
int run_df2(const Filter *filter, DF2State *state,
            double *x, int N, int debug, int export_csv) {

    FILE *file = NULL;

    if (export_csv == 1) {
        file = fopen("df2_output.csv", "w");

        if (file == NULL) {
            printf("Khong the tao file df2_output.csv!\n");
            return -1;
        }

        fprintf(file, "n,x,y");

        for (int i = 0; i < state->K; i++) {
            fprintf(file, ",w%d", i);
        }

        fprintf(file, "\n");
    }

    printf("\n===== DIRECT FORM II =====\n");

    if (debug == 0) {
        printf("y(n) = [");
    }

    for (int n = 0; n < N; n++) {
        double y;

        if (df2_process_sample(filter, state, x[n], &y) != 0) {
            printf("Loi Direct Form II tai n = %d\n", n);

            if (file != NULL) {
                fclose(file);
            }

            return -1;
        }

        if (debug == 1) {
            printf("\nn = %d | x = %.4f | y = %.4f\n", n, x[n], y);

            printf("States: ");
            for (int i = 0; i < state->K; i++) {
                printf("w[%d] = %.4f  ", i, state->w[i]);
            }
            printf("\n");
        }
        else {
            printf("%.4f", y);

            if (n < N - 1) {
                printf(", ");
            }
        }

        // Ghi mau dau vao, dau ra va trang thai vao CSV
        if (file != NULL) {
            fprintf(file, "%d,%.10g,%.10g", n, x[n], y);

            for (int i = 0; i < state->K; i++) {
                fprintf(file, ",%.10g", state->w[i]);
            }

            fprintf(file, "\n");
        }
    }

    if (debug == 0) {
        printf("]\n");
    }

    if (file != NULL) {
        fclose(file);
        printf("Da xuat du lieu: df2_output.csv\n");
    }

    return 0;
}


// Xu ly va xuat CSV theo Transposed DF-II
int run_tf2(const Filter *filter, TransposedDF2State *state,
            double *x, int N, int debug, int export_csv) {

    FILE *file = NULL;

    if (export_csv == 1) {
        file = fopen("tf_output.csv", "w");

        if (file == NULL) {
            printf("Khong the tao file tf_output.csv!\n");
            return -1;
        }

        fprintf(file, "n,x,y");

        for (int i = 0; i < state->K; i++) {
            fprintf(file, ",s%d", i);
        }

        fprintf(file, "\n");
    }

    printf("\n===== TRANSPOSED FORM II =====\n");

    if (debug == 0) {
        printf("y(n) = [");
    }

    for (int n = 0; n < N; n++) {
        double y;

        if (transposed_df2_process_sample(filter, state, x[n], &y) != 0) {
            printf("Loi Transposed Form II tai n = %d\n", n);

            if (file != NULL) {
                fclose(file);
            }

            return -1;
        }

        if (debug == 1) {
            printf("\nn = %d | x = %.4f | y = %.4f\n", n, x[n], y);

            printf("States: ");
            for (int i = 0; i < state->K; i++) {
                printf("s[%d] = %.4f  ", i, state->s[i]);
            }
            printf("\n");
        }
        else {
            printf("%.4f", y);

            if (n < N - 1) {
                printf(", ");
            }
        }

        // Ghi mau dau vao, dau ra va trang thai vao CSV
        if (file != NULL) {
            fprintf(file, "%d,%.10g,%.10g", n, x[n], y);

            for (int i = 0; i < state->K; i++) {
                fprintf(file, ",%.10g", state->s[i]);
            }

            fprintf(file, "\n");
        }
    }

    if (debug == 0) {
        printf("]\n");
    }

    if (file != NULL) {
        fclose(file);
        printf("Da xuat du lieu: tf_output.csv\n");
    }

    return 0;
}

// Luu he so bo loc vao CSV
int save_coefficients(const Filter *filter) {
    FILE *file = fopen("coefficients.csv", "w");

    if (file == NULL) {
        printf("Khong the tao coefficients.csv!\n");
        return -1;
    }

    fprintf(file, "k,b,a\n");

    for (int i = 0; i <= filter->K; i++) {
        fprintf(file, "%d,", i);

        if (i <= filter->L) {
            fprintf(file, "%.10g", filter->b[i]);
        }

        fprintf(file, ",");

        if (i <= filter->M) {
            fprintf(file, "%.10g", filter->a[i]);
        }

        fprintf(file, "\n");
    }

    fclose(file);

    printf("Da luu he so: coefficients.csv\n");
    return 0;
}

int main() {
    int L, M, N;
    int structure, signal_type;
    int debug, export_csv;

    // 1. Nhap bac bo loc
    printf("Nhap bac tu so L: ");
    scanf("%d", &L);

    printf("Nhap bac mau so M: ");
    scanf("%d", &M);

    if (L < 0 || M < 0) {
        printf("Bac bo loc khong hop le!\n");
        return 1;
    }

    // 2. Cap phat bo nho cho he so
    double *b_input = malloc((L + 1) * sizeof(double));
    double *a_input = malloc((M + 1) * sizeof(double));

    if (b_input == NULL || a_input == NULL) {
        printf("Khong the cap phat bo nho!\n");
        free(b_input);
        free(a_input);
        return 1;
    }

    // 3. Nhap he so tu so
    printf("\nNhap cac he so tu so b[k]:\n");

    for (int i = 0; i <= L; i++) {
        printf("b[%d] = ", i);
        scanf("%lf", &b_input[i]);
    }

    // 4. Nhap he so mau so
    printf("\nNhap cac he so mau so a[k]:\n");

    for (int i = 0; i <= M; i++) {
        printf("a[%d] = ", i);
        scanf("%lf", &a_input[i]);
    }

    // 5. Khoi tao bo loc
    Filter filter;

    if (filter_init(&filter, L, M, b_input, a_input) != 0) {
        printf("Khoi tao bo loc that bai!\n");
        free(b_input);
        free(a_input);
        return 1;
    }

    printf("\n===== THONG TIN BO LOC =====\n");
    printf("L = %d, M = %d, K = %d\n",
           filter.L, filter.M, filter.K);

    // 6. Chon cau truc bo loc
    printf("\n===== CHON CAU TRUC =====\n");
    printf("1. Direct Form II\n");
    printf("2. Transposed Direct Form II\n");
    printf("3. Chay ca hai\n");
    printf("Lua chon: ");
    scanf("%d", &structure);

    if (structure < 1 || structure > 3) {
        printf("Lua chon khong hop le!\n");
        free(b_input);
        free(a_input);
        return 1;
    }

    // 7. Nhap so mau
    printf("\nNhap so mau N: ");
    scanf("%d", &N);

    if (N <= 0) {
        printf("So mau N khong hop le!\n");
        free(b_input);
        free(a_input);
        return 1;
    }

    // 8. Cap phat bo nho cho tin hieu
    double *x = malloc(N * sizeof(double));

    if (x == NULL) {
        printf("Khong the cap phat bo nho!\n");
        free(b_input);
        free(a_input);
        return 1;
    }

    // 9. Chon loai tin hieu
    printf("\n===== TAO TIN HIEU DAU VAO =====\n");
    printf("1. Tin hieu xung\n");
    printf("2. Tin hieu buoc\n");
    printf("3. Tin hieu sin\n");
    printf("4. Tin hieu nhieu\n");
    printf("5. Nhap day mau thu cong\n");
    printf("Lua chon: ");
    scanf("%d", &signal_type);

    srand((unsigned int)time(NULL));

    if (generate_signal(x, N, signal_type) != 0) {
        printf("Tao tin hieu that bai!\n");
        free(x);
        free(b_input);
        free(a_input);
        return 1;
    }

    // 10. Hien thi tin hieu dau vao
    printf("\n===== TIN HIEU DAU VAO =====\n");

    for (int n = 0; n < N; n++) {
        printf("x[%d] = %.4f\n", n, x[n]);
    }

    // 11. Chon che do Debug
    printf("\n===== CHE DO DEBUG =====\n");
    printf("1. Bat Debug\n");
    printf("0. Tat Debug\n");
    printf("Lua chon: ");
    scanf("%d", &debug);

    if (debug != 0 && debug != 1) {
        printf("Lua chon Debug khong hop le!\n");
        free(x);
        free(b_input);
        free(a_input);
        return 1;
    }

    // 12. Chon xuat CSV
    printf("\n===== XUAT FILE CSV =====\n");
    printf("1. Co\n");
    printf("0. Khong\n");
    printf("Lua chon: ");
    scanf("%d", &export_csv);

    if (export_csv != 0 && export_csv != 1) {
        printf("Lua chon CSV khong hop le!\n");
        free(x);
        free(b_input);
        free(a_input);
        return 1;
    }

    // 13. Luu he so neu chon xuat CSV
    if (export_csv == 1) {
        if (save_coefficients(&filter) != 0) {
            free(x);
            free(b_input);
            free(a_input);
            return 1;
        }
    }

    // 14. Khoi tao trang thai DF-II
    DF2State df2;

    if (df2_state_init(&df2, filter.K) != 0) {
        printf("Khoi tao DF-II that bai!\n");
        free(x);
        free(b_input);
        free(a_input);
        return 1;
    }

    // 15. Khoi tao trang thai Transposed DF-II
    TransposedDF2State tdf2;

    if (transposed_df2_state_init(&tdf2, filter.K) != 0) {
        printf("Khoi tao Transposed DF-II that bai!\n");
        df2_state_free(&df2);
        free(x);
        free(b_input);
        free(a_input);
        return 1;
    }

    // 16. Xu ly theo cau truc da chon

    if (structure == 1 || structure == 3) {
        df2_state_reset(&df2);

        run_df2(&filter, &df2, x, N, debug, export_csv);
    }

    if (structure == 2 || structure == 3) {
        transposed_df2_state_reset(&tdf2);

        run_tf2(&filter, &tdf2, x, N, debug, export_csv);
    }

    // 17. Giai phong bo nho
    free(x);
    transposed_df2_state_free(&tdf2);
    df2_state_free(&df2);

    free(b_input);
    free(a_input);

    return 0;
}