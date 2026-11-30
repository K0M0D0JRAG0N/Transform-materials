#include <stdlib.h>
#include "tf.h"

// Khoi tao trang thai TF 
int transposed_df2_state_init(TransposedDF2State *state, int K) {
    if (state == NULL || K < 0) { // cau truc khong hop le hoac so luong thanh ghi khong hop le
        return -1;
    }

    state->K = K; // luu so luong thanh ghi trang thai vao state

    if (K > 0) {
        state->s = calloc(K, sizeof(double));

        if (state->s == NULL) {
            state->K = 0;
            return -1;
        }
    } else {
        state->s = NULL;
    }

    return 0;
}

// Reset trang thai TF
void transposed_df2_state_reset(TransposedDF2State *state) {
    if (state == NULL) { // cau truc khong hop le thi ket thuc
        return;
    }

    for (int i = 0; i < state->K; i++) { // // lan luot gan 0 cho tung phan tu s[i]
        state->s[i] = 0.0;
    }
}

// Giai phong bo nho
void transposed_df2_state_free(TransposedDF2State *state) {
    if (state == NULL) {
        return;
    }

    free(state->s); // thu hoi vung nho calloc() cap phat
    state->s = NULL;
    state->K = 0;
}

// Xu ly mau theo Transposed Form
int transposed_df2_process_sample(const Filter *filter, TransposedDF2State *state, double x, double *y){
    if (filter == NULL || state == NULL || y == NULL) { // kiem tra filter, state, y co ton tai khong
        return -1;
    }

    if (state->K != filter->K || (state->K > 0 && state->s == NULL)) { // kiem tra so thanh ghi trang thai khop voi so thanh ghi can thiet filter khong
        return -1;
    }

    // Tinh dau ra
    double output = filter->b[0] * x;

    if (state->K > 0) {
        output += state->s[0]; // y = b0.x + s1 
    }

    // Cap nhat cac trang thai noi
    for (int i = 0; i < state->K; i++) {
        // Kiem tra he so a(i+1) và b(i+1) co ton tai trong mang khong 
        double b_i = 0.0; 
        double a_i = 0.0;

    if (i + 1 <= filter->L) {
        b_i = filter->b[i + 1]; // neu co b(i+1) thi gan cho b(i)
    }
    if (i + 1 <= filter->M) {
        a_i = filter->a[i + 1]; // neu co a(i+1) thi gan cho a(i)
    }
        double next_state = b_i * x - a_i * output; // s(i) = b(i).x - a(i).y

        if (i + 1 < state->K) {
            next_state += state->s[i + 1]; // s(i) = s(i) + s(i+1) = b(i).x - a(i).y + s(i+1)
        }
        state->s[i] = next_state; // cap nhat trang thai moi s(i)
    }

    *y = output;

    return 0;
}