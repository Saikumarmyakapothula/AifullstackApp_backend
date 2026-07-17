import pypdf
import docx
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from .models import Resume, ResumeAnalysis
from .serializers import ResumeSerializer, ResumeUploadSerializer


def extract_text(file, filename):
    text = ""
    if filename.endswith('.pdf'):
        reader = pypdf.PdfReader(file)
        for page in reader.pages:
            text += page.extract_text() or ""
    elif filename.endswith('.docx'):
        doc = docx.Document(file)
        for para in doc.paragraphs:
            text += para.text + "\n"
    return text.strip()


class ResumeListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ResumeUploadSerializer
        return ResumeSerializer

    def get_queryset(self):
        return Resume.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file provided.'}, status=status.HTTP_400_BAD_REQUEST)

        filename = file.name.lower()
        if not (filename.endswith('.pdf') or filename.endswith('.docx')):
            return Response({'error': 'Only PDF and DOCX files are supported.'}, status=status.HTTP_400_BAD_REQUEST)

        extracted_text = extract_text(file, filename)
        file.seek(0)

        # Deactivate previous resumes
        Resume.objects.filter(user=request.user).update(is_active=False)

        resume = Resume.objects.create(
            user=request.user,
            file=file,
            original_filename=file.name,
            extracted_text=extracted_text,
            is_active=True,
        )
        return Response(ResumeSerializer(resume).data, status=status.HTTP_201_CREATED)


class ResumeDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ResumeSerializer

    def get_queryset(self):
        return Resume.objects.filter(user=self.request.user)


class ActiveResumeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        resume = Resume.objects.filter(user=request.user, is_active=True).first()
        if not resume:
            return Response({'detail': 'No active resume found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(ResumeSerializer(resume).data)
