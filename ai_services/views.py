from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from resumes.models import Resume, ResumeAnalysis
from interviews.models import MockInterview, ChatHistory
from applications.models import Application
from .services import (
    parse_resume, analyze_resume,
    generate_cover_letter, generate_interview_questions,
    evaluate_answer, career_chat
)
from jobs.services import embedding_match_for_job


class ParseResumeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        resume = Resume.objects.filter(user=request.user, is_active=True).first()
        if not resume:
            return Response({'error': 'No active resume found. Please upload a resume first.'}, status=status.HTTP_404_NOT_FOUND)
        if not resume.extracted_text:
            return Response({'error': 'Resume text could not be extracted.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            parsed = parse_resume(resume.extracted_text)
            resume.parsed_data = parsed
            resume.save()
            return Response({'parsed_data': parsed})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AnalyzeResumeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        resume = Resume.objects.filter(user=request.user, is_active=True).first()
        if not resume:
            return Response({'error': 'No active resume found.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            parsed = resume.parsed_data or {}
            result = analyze_resume(resume.extracted_text, parsed)
            analysis, _ = ResumeAnalysis.objects.update_or_create(
                resume=resume,
                defaults={
                    'ats_score': result.get('ats_score', 0),
                    'grammar_score': result.get('grammar_score', 0),
                    'keyword_score': result.get('keyword_score', 0),
                    'overall_score': result.get('overall_score', 0),
                    'missing_keywords': result.get('missing_keywords', []),
                    'strong_sections': result.get('strong_sections', []),
                    'weak_sections': result.get('weak_sections', []),
                    'suggestions': result.get('suggestions', []),
                    'raw_feedback': result.get('raw_feedback', ''),
                }
            )
            from resumes.serializers import ResumeAnalysisSerializer
            return Response(ResumeAnalysisSerializer(analysis).data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class JobMatchView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        job_id = request.data.get('job_id')
        if not job_id:
            return Response({'error': 'job_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
        resume = Resume.objects.filter(user=request.user, is_active=True).first()
        if not resume:
            return Response({'error': 'No active resume found.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            from jobs.models import Job
            job = Job.objects.get(id=job_id)
            result = embedding_match_for_job(resume, job)
            return Response(result)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GenerateCoverLetterView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        job_id = request.data.get('job_id')
        resume = Resume.objects.filter(user=request.user, is_active=True).first()
        if not resume:
            return Response({'error': 'No active resume found.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            from jobs.models import Job
            job = Job.objects.get(id=job_id)
            letter = generate_cover_letter(resume.extracted_text, job.title, job.company, job.description)
            return Response({'cover_letter': letter})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MockInterviewGenerateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        job_role = request.data.get('job_role', '')
        if not job_role:
            return Response({'error': 'job_role is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            questions = generate_interview_questions(job_role)
            interview = MockInterview.objects.create(
                user=request.user,
                job_role=job_role,
                questions=questions,
            )
            return Response({'interview_id': interview.id, 'questions': questions})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EvaluateAnswerView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        question = request.data.get('question', '')
        answer = request.data.get('answer', '')
        job_role = request.data.get('job_role', '')
        interview_id = request.data.get('interview_id')
        if not all([question, answer, job_role]):
            return Response({'error': 'question, answer, and job_role are required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            result = evaluate_answer(question, answer, job_role)
            if interview_id:
                interview = MockInterview.objects.filter(id=interview_id, user=request.user).first()
                if interview:
                    answers = interview.answers or []
                    feedback = interview.feedback or []
                    answers.append({'question': question, 'answer': answer})
                    feedback.append(result)
                    interview.answers = answers
                    interview.feedback = feedback
                    interview.save()
            return Response(result)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CareerChatView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        message = request.data.get('message', '')
        provider = request.data.get('provider', 'groq')
        if not message:
            return Response({'error': 'message is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            # Build user context
            resume = Resume.objects.filter(user=request.user, is_active=True).first()
            skills = resume.parsed_data.get('skills', []) if resume and resume.parsed_data else []
            total_apps = Application.objects.filter(user=request.user).count()
            recent_roles = list(Application.objects.filter(user=request.user).select_related('job').values_list('job__title', flat=True)[:5])

            user_context = {
                'skills': ', '.join(skills),
                'total_applications': total_apps,
                'recent_roles': ', '.join(recent_roles),
            }

            # Save user message
            ChatHistory.objects.create(user=request.user, role='user', content=message)

            # Get recent history for context
            history = ChatHistory.objects.filter(user=request.user).order_by('-created_at')[:10]
            messages = [{'role': h.role, 'content': h.content} for h in reversed(history)]

            reply = career_chat(messages, user_context, provider=provider)

            # Save assistant reply
            ChatHistory.objects.create(user=request.user, role='assistant', content=reply)

            return Response({'reply': reply})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DashboardStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from resumes.models import ResumeAnalysis
        resume = Resume.objects.filter(user=request.user, is_active=True).first()
        apps = Application.objects.filter(user=request.user)

        ats_score = None
        if resume:
            analysis = ResumeAnalysis.objects.filter(resume=resume).first()
            if analysis:
                ats_score = analysis.overall_score

        status_choices = ['applied', 'interview', 'offer', 'rejected', 'withdrawn']
        status_counts = {s: apps.filter(status=s).count() for s in status_choices}

        return Response({
            'ats_score': ats_score,
            'resume_uploaded': resume is not None,
            'total_applications': apps.count(),
            'status_counts': status_counts,
            'interviews_completed': MockInterview.objects.filter(user=request.user, completed=True).count(),
        })
