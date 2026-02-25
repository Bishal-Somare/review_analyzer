import json
from django.http import JsonResponse
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from .gemini_service import analyze_review_async


@method_decorator(csrf_exempt, name="dispatch")
class AnalyzeReviewView(View):

    async def post(self, request):
        try:
            body = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON body."}, status=400)

        review_text = body.get("reviewText", "").strip()

        if not review_text:
            return JsonResponse({"error": "reviewText is required."}, status=400)

        if len(review_text) < 10:
            return JsonResponse({"error": "reviewText is too short."}, status=400)

        try:
            result = await analyze_review_async(review_text)
            return JsonResponse(result, status=200)
        except ValueError as e:
            return JsonResponse({"error": "Failed to parse Gemini response.", "details": str(e)}, status=502)
        except RuntimeError as e:
            return JsonResponse({"error": str(e)}, status=500)
        except Exception as e:
            return JsonResponse({"error": "Gemini API call failed.", "details": str(e)}, status=503)
        except Exception as e:
          import traceback
          traceback.print_exc() 
          return JsonResponse({"error": "Gemini API call failed.", "details": str(e)}, status=503)