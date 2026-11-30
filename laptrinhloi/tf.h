#ifndef TF_H
#define TF_H
#include "filter.h"

// Khai bao cau truc trang thai Transposed Form
typedef struct {
    int K; // so phan tu mang s
    double *s; // dia chi mang luu tru cac gia tri trang thai s
} TransposedDF2State;

// Khai bao nguyen mau ham Transposed Form
int transposed_df2_state_init(TransposedDF2State *state, int K); // khoi tao mang trang thai s
void transposed_df2_state_reset(TransposedDF2State *state); // reset trang thai s
void transposed_df2_state_free(TransposedDF2State *state); // giai phong bo nho
int transposed_df2_process_sample(const Filter *filter, TransposedDF2State *state, double x, double *y); // ham xu ly mau theo TF

#endif