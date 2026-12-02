import { NextResponse } from 'next/server';
import { createAdminClient } from '@/lib/supabase/admin';

export async function GET() {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const publishableKey = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
  const secretKey = process.env.SUPABASE_SECRET_KEY;

  if (!url || !publishableKey || !secretKey) {
    return NextResponse.json(
      {
        status: 'error',
        message: 'Missing one or more required values in .env.local',
        checks: {
          hasUrl: Boolean(url),
          hasPublishableKey: Boolean(publishableKey),
          hasSecretKey: Boolean(secretKey),
        },
      },
      { status: 500 }
    );
  }

  try {
    const pubResponse = await fetch(`${url}/auth/v1/settings`, {
      headers: { apikey: publishableKey },
      cache: 'no-store',
    });

    const adminClient = createAdminClient();
    const { error: adminError } = await adminClient.auth.admin.listUsers({
      page: 1,
      perPage: 1,
    });

    const publishableKeyValid = pubResponse.ok;
    const secretKeyValid = !adminError;

    if (!publishableKeyValid || !secretKeyValid) {
      return NextResponse.json(
        {
          status: 'error',
          message: 'Supabase reachable, but one or more API keys failed verification.',
          checks: {
            publishableKeyValid,
            secretKeyValid,
            adminError: adminError?.message ?? null,
          },
        },
        { status: 500 }
      );
    }

    return NextResponse.json({
      status: 'ok',
      app: 'Valad-DDops',
      database: 'connected',
      checks: {
        publishableKeyValid: true,
        secretKeyValid: true,
      },
      checkedAt: new Date().toISOString(),
    });
  } catch (err) {
    return NextResponse.json(
      {
        status: 'error',
        message: err instanceof Error ? err.message : 'Unable to reach Supabase.',
      },
      { status: 500 }
    );
  }
}