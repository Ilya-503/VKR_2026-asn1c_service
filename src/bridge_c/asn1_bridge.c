#include "asn1_bridge.h"
#include "asn1_type_registry.h"

#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "ber_decoder.h"
#include "der_encoder.h"
#include "jer_decoder.h"
#include "jer_encoder.h"

typedef struct DynBuf {
    uint8_t *data;
    size_t size;
    size_t cap;
} DynBuf;

static int set_error(char **out_err, const char *fmt, ...) {
    va_list ap;
    va_list ap2;
    int needed;
    char *msg;

    if(!out_err) return -1;

    va_start(ap, fmt);
    va_copy(ap2, ap);
    needed = vsnprintf(NULL, 0, fmt, ap);
    va_end(ap);
    if(needed < 0) {
        va_end(ap2);
        *out_err = NULL;
        return -1;
    }

    msg = (char *)malloc((size_t)needed + 1);
    if(!msg) {
        va_end(ap2);
        *out_err = NULL;
        return -1;
    }

    (void)vsnprintf(msg, (size_t)needed + 1, fmt, ap2);
    va_end(ap2);
    *out_err = msg;
    return -1;
}

static int dynbuf_append(const void *buf, size_t size, void *key) {
    DynBuf *out = (DynBuf *)key;
    size_t new_size;
    size_t new_cap;
    uint8_t *new_data;

    if(size == 0) return 0;
    if(!out || !buf) return -1;

    new_size = out->size + size;
    if(new_size > out->cap) {
        new_cap = out->cap ? out->cap : 256;
        while(new_cap < new_size) {
            if(new_cap > ((size_t)-1) / 2) return -1;
            new_cap *= 2;
        }
        new_data = (uint8_t *)realloc(out->data, new_cap);
        if(!new_data) return -1;
        out->data = new_data;
        out->cap = new_cap;
    }

    memcpy(out->data + out->size, buf, size);
    out->size = new_size;
    return 0;
}

static void dynbuf_free(DynBuf *b) {
    if(!b) return;
    free(b->data);
    b->data = NULL;
    b->size = 0;
    b->cap = 0;
}

static asn_TYPE_descriptor_t *resolve_type(const char *type_name) {
    size_t i;
    if(!type_name || type_name[0] == '\0') return NULL;
    for(i = 0; i < asn1_type_bindings_count; ++i) {
        if(strcmp(asn1_type_bindings[i].name, type_name) == 0) {
            return asn1_type_bindings[i].td;
        }
    }
    return NULL;
}

static void asn_struct_free_by_td(asn_TYPE_descriptor_t *td, void *ptr) {
    if(!td || !ptr) return;
    td->op->free_struct(td, ptr, ASFM_FREE_EVERYTHING);
}

void asn1_free_buffer(void *ptr) { free(ptr); }

int asn1_json_to_der(const char *type_name,
                     const char *json,
                     uint8_t **out_der,
                     size_t *out_der_len,
                     char **out_err) {
    asn_TYPE_descriptor_t *td = NULL;
    void *decoded = NULL;
    asn_dec_rval_t dr;
    asn_enc_rval_t er;
    DynBuf out = {0};

    if(out_der) *out_der = NULL;
    if(out_der_len) *out_der_len = 0;
    if(out_err) *out_err = NULL;

    if(!json || !out_der || !out_der_len || !out_err) {
        return set_error(out_err, "invalid arguments");
    }

    td = resolve_type(type_name);
    if(!td) {
        return set_error(
            out_err,
            "unknown type '%s' (supported: %s)",
            type_name ? type_name : "(null)",
            asn1_supported_types_json);
    }

    dr = jer_decode(NULL, td, &decoded, json, strlen(json));
    if(dr.code != RC_OK) {
        asn_struct_free_by_td(td, decoded);
        return set_error(out_err,
                         "jer_decode failed: code=%d consumed=%zu",
                         dr.code,
                         dr.consumed);
    }

    er = der_encode(td, decoded, dynbuf_append, &out);
    asn_struct_free_by_td(td, decoded);
    if(er.encoded == -1) {
        dynbuf_free(&out);
        return set_error(out_err, "der_encode failed");
    }

    if(out.size == 0 || !out.data) {
        dynbuf_free(&out);
        return set_error(out_err, "der_encode produced empty output");
    }

    *out_der = out.data;
    *out_der_len = out.size;
    return 0;
}

int asn1_der_to_json(const char *type_name,
                     const uint8_t *der,
                     size_t der_len,
                     char **out_json,
                     char **out_err) {
    asn_TYPE_descriptor_t *td = NULL;
    void *decoded = NULL;
    asn_dec_rval_t dr;
    asn_enc_rval_t er;
    DynBuf out = {0};
    char *json = NULL;

    if(out_json) *out_json = NULL;
    if(out_err) *out_err = NULL;

    if(!der || der_len == 0 || !out_json || !out_err) {
        return set_error(out_err, "invalid arguments");
    }

    td = resolve_type(type_name);
    if(!td) {
        return set_error(
            out_err,
            "unknown type '%s' (supported: %s)",
            type_name ? type_name : "(null)",
            asn1_supported_types_json);
    }

    dr = ber_decode(NULL, td, &decoded, der, der_len);
    if(dr.code != RC_OK) {
        asn_struct_free_by_td(td, decoded);
        return set_error(out_err,
                         "ber_decode failed: code=%d consumed=%zu",
                         dr.code,
                         dr.consumed);
    }

    if(dr.consumed != der_len) {
        asn_struct_free_by_td(td, decoded);
        return set_error(out_err,
                         "ber_decode consumed %zu of %zu bytes",
                         dr.consumed,
                         der_len);
    }

    er = jer_encode(td, decoded, JER_F, dynbuf_append, &out);
    asn_struct_free_by_td(td, decoded);
    if(er.encoded == -1) {
        dynbuf_free(&out);
        return set_error(out_err, "jer_encode failed");
    }

    json = (char *)malloc(out.size + 1);
    if(!json) {
        dynbuf_free(&out);
        return set_error(out_err, "out of memory");
    }

    memcpy(json, out.data, out.size);
    json[out.size] = '\0';
    dynbuf_free(&out);
    *out_json = json;
    return 0;
}

int asn1_list_supported_types(char **out_json, char **out_err) {
    size_t len;
    char *copy;

    if(out_json) *out_json = NULL;
    if(out_err) *out_err = NULL;

    if(!out_json || !out_err) return set_error(out_err, "invalid arguments");

    len = strlen(asn1_supported_types_json);
    copy = (char *)malloc(len + 1);
    if(!copy) return set_error(out_err, "out of memory");
    memcpy(copy, asn1_supported_types_json, len + 1);
    *out_json = copy;
    return 0;
}
