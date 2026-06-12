"""
API Documentation untuk MotoPulse
"""

API_DOCS = {
    "info": {
        "title": "MotoPulse API",
        "version": "1.0.0",
        "description": "Backend API untuk Motorcycle Service Booking System"
    },
    "endpoints": {
        "AUTH": {
            "register": {
                "method": "POST",
                "url": "/api/auth/register",
                "auth": False,
                "body": {
                    "name": "string (required)",
                    "phone": "string (required)",
                    "email": "string (required)",
                    "password": "string (required)"
                },
                "response": {
                    "ok": "boolean",
                    "msg": "string",
                    "user": {
                        "id": "string",
                        "name": "string",
                        "email": "string",
                        "role": "string"
                    }
                }
            },
            "login": {
                "method": "POST",
                "url": "/api/auth/login",
                "auth": False,
                "body": {
                    "email": "string (required)",
                    "password": "string (required)"
                },
                "response": {
                    "ok": "boolean",
                    "msg": "string",
                    "user": {
                        "id": "string",
                        "name": "string",
                        "email": "string",
                        "role": "string"
                    }
                }
            },
            "logout": {
                "method": "POST",
                "url": "/api/auth/logout",
                "auth": True,
                "body": {},
                "response": {
                    "ok": "boolean",
                    "msg": "string"
                }
            },
            "profile": {
                "method": "GET",
                "url": "/api/auth/profile",
                "auth": True,
                "response": {
                    "ok": "boolean",
                    "user": {
                        "id": "string",
                        "name": "string",
                        "email": "string",
                        "role": "string"
                    }
                }
            }
        },
        "SERVICES": {
            "get_all": {
                "method": "GET",
                "url": "/api/services",
                "auth": False,
                "response": {
                    "ok": "boolean",
                    "services": [
                        {
                            "id": "string",
                            "name": "string",
                            "description": "string",
                            "price": "number",
                            "duration": "string",
                            "popular": "boolean"
                        }
                    ]
                }
            }
        },
        "BOOKINGS": {
            "create": {
                "method": "POST",
                "url": "/api/bookings",
                "auth": True,
                "body": {
                    "service_ids": "array of strings (required)",
                    "booking_date": "string YYYY-MM-DD (required)",
                    "time_slot": "string HH:MM (required)",
                    "motor": {
                        "brand": "string",
                        "model": "string",
                        "plate": "string",
                        "year": "string",
                        "color": "string"
                    }
                },
                "response": {
                    "ok": "boolean",
                    "msg": "string",
                    "booking_id": "string",
                    "payment": {
                        "method": "string",
                        "status": "string",
                        "reference": "string",
                        "amount_due": "number"
                    }
                }
            },
            "get_user_bookings": {
                "method": "GET",
                "url": "/api/bookings",
                "auth": True,
                "response": {
                    "ok": "boolean",
                    "bookings": [
                        {
                            "id": "string",
                            "user_id": "string",
                            "service_id": "string",
                            "booking_date": "string",
                            "time_slot": "string",
                            "status": "string",
                            "service_name": "string",
                            "price": "number"
                        }
                    ]
                }
            },
            "get_booking_detail": {
                "method": "GET",
                "url": "/api/bookings/<booking_id>",
                "auth": True,
                "response": {
                    "ok": "boolean",
                    "booking": {
                        "id": "string",
                        "user_id": "string",
                        "service_id": "string",
                        "booking_date": "string",
                        "time_slot": "string",
                        "status": "string",
                        "payment_method": "string",
                        "payment_status": "string",
                        "payment_reference": "string",
                        "amount_due": "number",
                        "service_name": "string",
                        "price": "number"
                    }
                }
            },
        },
        "ADMIN": {
            "get_all_bookings": {
                "method": "GET",
                "url": "/api/admin/bookings",
                "auth": True,
                "admin": True,
                "response": {
                    "ok": "boolean",
                    "bookings": [
                        {
                            "id": "string",
                            "user_name": "string",
                            "phone": "string",
                            "service_name": "string",
                            "booking_date": "string",
                            "time_slot": "string",
                            "status": "string"
                        }
                    ]
                }
            },
            "update_booking_status": {
                "method": "PUT",
                "url": "/api/admin/bookings/<booking_id>/status",
                "auth": True,
                "admin": True,
                "body": {
                    "status": "string (Pending|Dikonfirmasi|Dalam Antrian|Proses Servis|Selesai)"
                },
                "response": {
                    "ok": "boolean",
                    "msg": "string"
                }
            },
            "get_stats": {
                "method": "GET",
                "url": "/api/admin/stats",
                "auth": True,
                "admin": True,
                "response": {
                    "ok": "boolean",
                    "stats": {
                        "total_users": "number",
                        "total_bookings": "number",
                        "revenue": "number",
                        "status_breakdown": {
                            "Pending": "number",
                            "Dikonfirmasi": "number"
                        }
                    }
                }
            }
        },
        "CHAT": {
            "send_message": {
                "method": "POST",
                "url": "/api/chat",
                "auth": True,
                "body": {
                    "message": "string (required)"
                },
                "response": {
                    "ok": "boolean",
                    "response": "string"
                }
            }
        }
    },
    "status_codes": {
        "200": "OK - Request berhasil",
        "201": "Created - Resource berhasil dibuat",
        "400": "Bad Request - Ada error di request",
        "401": "Unauthorized - Authentication diperlukan",
        "403": "Forbidden - Admin access diperlukan",
        "404": "Not Found - Resource tidak ditemukan",
        "500": "Internal Server Error"
    }
}

if __name__ == '__main__':
    import json
    print(json.dumps(API_DOCS, indent=2, ensure_ascii=False))
