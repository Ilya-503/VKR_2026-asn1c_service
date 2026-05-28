#ifndef ASN1_TYPE_REGISTRY_H
#define ASN1_TYPE_REGISTRY_H

#include <stddef.h>

#include "asn_application.h"

typedef struct TypeBinding {
    const char *name;
    asn_TYPE_descriptor_t *td;
} TypeBinding;

extern const TypeBinding asn1_type_bindings[];
extern const size_t asn1_type_bindings_count;
extern const char *asn1_supported_types_json;

#endif
