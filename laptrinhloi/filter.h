#ifndef FILTER_H
#define FILTER_H

// Khai bao cau truc Filter
typedef struct {
    int L;          // Bac tu so
    int M;          // Bac mau so
    int K;          // So thanh ghi trang thai
    const double *b;      // Mang he so tu so
    const double *a;      // Mang he so mau so
} Filter;

// Khai bao nguyen mau ham loc
int filter_init(Filter *filter, int L, int M, const double *b_input, const double *a_input); // Ham khoi tao bo loc
void filter_reset(Filter *filter); // Ham reset bo loc

#endif