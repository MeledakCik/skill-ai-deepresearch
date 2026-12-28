package dev.depup.agentfixture;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public final class DraftReviewActivity extends Activity {
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        String title = getIntent().getStringExtra("title");
        String date = getIntent().getStringExtra("date");
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        int padding = Math.round(24 * getResources().getDisplayMetrics().density);
        layout.setPadding(padding, padding, padding, padding);
        TextView review = new TextView(this);
        review.setId(R.id.review_text);
        review.setText("Review: " + title + " — " + date);
        review.setTextSize(20);
        layout.addView(review);
        Button confirm = new Button(this);
        confirm.setId(R.id.review_confirm);
        confirm.setText("Confirm task");
        confirm.setOnClickListener(v -> {
            Intent result = new Intent();
            result.putExtra("title", title);
            result.putExtra("date", date);
            setResult(RESULT_OK, result);
            finish();
        });
        layout.addView(confirm);
        Button cancel = new Button(this);
        cancel.setId(R.id.review_cancel);
        cancel.setText("Cancel review");
        cancel.setOnClickListener(v -> {
            setResult(RESULT_CANCELED);
            finish();
        });
        layout.addView(cancel);
        setContentView(layout);
    }
}
