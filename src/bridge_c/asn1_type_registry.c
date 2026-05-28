#include "asn1_type_registry.h"
#include "AuditEvent.h"
#include "CAM.h"
#include "DENM.h"
#include "Message.h"

const TypeBinding asn1_type_bindings[] = {
    {"AuditModule.AuditEvent", &asn_DEF_AuditEvent},
    {"CAM-PDU-Descriptions.CAM", &asn_DEF_CAM},
    {"DENM-PDU-Descriptions.DENM", &asn_DEF_DENM},
    {"MyModule.Message", &asn_DEF_Message},
    {"AuditEvent", &asn_DEF_AuditEvent},
    {"CAM", &asn_DEF_CAM},
    {"DENM", &asn_DEF_DENM},
    {"Message", &asn_DEF_Message},
};

const size_t asn1_type_bindings_count =
    sizeof(asn1_type_bindings) / sizeof(asn1_type_bindings[0]);

const char *asn1_supported_types_json =
    "[\n"
    "  \"AuditModule.AuditEvent\",\n"
    "  \"CAM-PDU-Descriptions.CAM\",\n"
    "  \"DENM-PDU-Descriptions.DENM\",\n"
    "  \"MyModule.Message\"\n"
    "]";
