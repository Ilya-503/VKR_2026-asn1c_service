#ifndef ASN1_BRIDGE_H
#define ASN1_BRIDGE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/*
 * Convert JER JSON string to DER bytes for a named ASN.1 type.
 * Caller must free *out_der and *out_err via asn1_free_buffer().
 */
int asn1_json_to_der(const char *type_name,
                     const char *json,
                     uint8_t **out_der,
                     size_t *out_der_len,
                     char **out_err);

/*
 * Convert DER bytes to JER JSON string for a named ASN.1 type.
 * Caller must free *out_json and *out_err via asn1_free_buffer().
 */
int asn1_der_to_json(const char *type_name,
                     const uint8_t *der,
                     size_t der_len,
                     char **out_json,
                     char **out_err);

/*
 * Return JSON array of fully-qualified type names.
 * Caller must free *out_json and *out_err via asn1_free_buffer().
 */
int asn1_list_supported_types(char **out_json, char **out_err);

/* Free memory returned by this library. */
void asn1_free_buffer(void *ptr);

#ifdef __cplusplus
}
#endif

#endif
